"""Export the dbt marts to Tableau-ready files.

Writes:
  tableau/data/*.csv                     one CSV per table, readable column names (works in Tableau Public)
  tableau/marketplace_analytics.hyper    the same tables in Tableau's native extract format (Tableau Desktop)

    python scripts/export_tableau.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

# table name in Tableau -> SQL against the warehouse
TABLES = {
    "Orders": """
        select order_id, customer_unique_id as customer_id, purchase_date, purchase_month as month,
               customer_state, customer_region, customer_city, order_status,
               is_delivered as delivered, is_canceled as canceled, items, gmv, freight, order_value,
               payment_type, installments, main_category as category, main_seller_id as seller_id, seller_state,
               delivery_days, promised_days, days_vs_promise, is_late as late, delivery_bucket as delivery_outcome,
               seller_dispatch_late, review_score, is_low_review as low_review, is_five_star as five_star,
               customer_order_number > 1 as repeat_order, round(distance_km, 1) as distance_km, in_analysis_period
        from fct_orders""",
    "Order Items": """
        select order_id, item_number, product_id, category, seller_id, seller_state, price, freight,
               purchase_date, purchase_month as month, customer_state, customer_region, order_status,
               is_delivered as delivered, is_canceled as canceled, is_late as late, delivery_days, review_score,
               is_low_review as low_review, in_analysis_period
        from fct_order_items""",
    "Seller Scorecard": """
        select seller_id, state, region, city, tier, status, orders, items, gmv, avg_review, low_review_rate,
               late_rate, dispatch_late_rate, cancel_rate, active_months, last_active_month
        from mart_seller_scorecard""",
    "Monthly KPIs": "select * from mart_monthly_kpis",
    "State KPIs": "select * from mart_state_kpis",
    "Category KPIs": "select * from mart_category_kpis",
    "Review Drivers": "select * from mart_review_drivers",
    "Cohort Retention": "select * from mart_cohort_retention",
    "Data Quality": "select * from mart_data_quality",
}

ACRONYMS = {"gmv": "GMV", "id": "ID", "kpis": "KPIs", "km": "km", "yoy": "YoY", "mom": "MoM"}


def nice(col: str) -> str:
    return " ".join(ACRONYMS.get(w, w.capitalize()) for w in col.split("_"))


def write_hyper(frames: dict[str, pd.DataFrame], path: Path) -> None:
    from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, SqlType, TableDefinition,
                                 TableName, Telemetry)

    def sql_type(s: pd.Series):
        if pd.api.types.is_bool_dtype(s):
            return SqlType.bool()
        if pd.api.types.is_integer_dtype(s):
            return SqlType.big_int()
        if pd.api.types.is_float_dtype(s):
            return SqlType.double()
        if pd.api.types.is_datetime64_any_dtype(s):
            return SqlType.date()
        return SqlType.text()

    path.unlink(missing_ok=True)
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hyper:
        with Connection(hyper.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as conn:
            conn.catalog.create_schema_if_not_exists("Extract")
            for name, df in frames.items():
                table = TableDefinition(TableName("Extract", name),
                                        [TableDefinition.Column(c, sql_type(df[c])) for c in df.columns])
                conn.catalog.create_table(table)
                rows = []
                for rec in df.itertuples(index=False):
                    row = []
                    for v in rec:
                        if v is None or (not isinstance(v, (str, bytes)) and pd.isna(v)):
                            row.append(None)
                        elif isinstance(v, pd.Timestamp):
                            row.append(v.date())
                        elif hasattr(v, "item"):          # numpy scalar -> python
                            row.append(v.item())
                        else:
                            row.append(v)
                    rows.append(row)
                with Inserter(conn, table) as ins:
                    ins.add_rows(rows)
                    ins.execute()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/warehouse.duckdb")
    ap.add_argument("--out", default="tableau")
    ap.add_argument("--no-hyper", action="store_true", help="skip the .hyper file (CSV only)")
    args = ap.parse_args()

    out = Path(args.out)
    (out / "data").mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(args.db, read_only=True)
    frames = {}
    for name, sql in TABLES.items():
        df = con.sql(sql).df()
        for c in df.columns:  # dates as plain dates, nullable booleans kept as booleans
            if pd.api.types.is_datetime64_any_dtype(df[c]):
                df[c] = pd.to_datetime(df[c]).dt.normalize()
            elif df[c].dtype == object and df[c].dropna().map(type).eq(bool).all() and df[c].notna().any():
                df[c] = df[c].astype("boolean")
        df.columns = [nice(c) for c in df.columns]
        frames[name] = df
        csv = out / "data" / f"{name.lower().replace(' ', '_')}.csv"
        df.to_csv(csv, index=False, date_format="%Y-%m-%d")
        print(f"{name:18s} {len(df):>8,} rows -> {csv}")
    if not args.no_hyper:
        write_hyper(frames, out / "marketplace_analytics.hyper")
        print(f"Hyper extract      -> {out / 'marketplace_analytics.hyper'}")


if __name__ == "__main__":
    main()
