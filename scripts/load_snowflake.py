"""Load the 9 raw Olist tables into Snowflake (database MARKETPLACE, schema RAW), ready for dbt.

One-time setup:
    pip install -r requirements-snowflake.txt
    # Snowflake trial: https://signup.snowflake.com (30 days, no card). Then set:
    export SNOWFLAKE_ACCOUNT=<account identifier, e.g. abc12345.eu-west-1>
    export SNOWFLAKE_USER=<user>
    export SNOWFLAKE_PASSWORD=<password>
    # optional: SNOWFLAKE_ROLE (ACCOUNTADMIN), SNOWFLAKE_WAREHOUSE (COMPUTE_WH), SNOWFLAKE_DATABASE (MARKETPLACE)

Run:
    python scripts/download_data.py
    python scripts/load_snowflake.py
    cd dbt && dbt build --target snowflake --profiles-dir .
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pandas as pd

TABLES = {  # Snowflake table name -> CSV file
    "ORDERS": "olist_orders_dataset.csv",
    "ORDER_ITEMS": "olist_order_items_dataset.csv",
    "ORDER_PAYMENTS": "olist_order_payments_dataset.csv",
    "ORDER_REVIEWS": "olist_order_reviews_dataset.csv",
    "CUSTOMERS": "olist_customers_dataset.csv",
    "SELLERS": "olist_sellers_dataset.csv",
    "PRODUCTS": "olist_products_dataset.csv",
    "GEOLOCATION": "olist_geolocation_dataset.csv",
    "CATEGORY_TRANSLATION": "product_category_name_translation.csv",
}


def main(raw_dir: str = "data/raw") -> None:
    import snowflake.connector
    from snowflake.connector.pandas_tools import write_pandas

    database = os.environ.get("SNOWFLAKE_DATABASE", "MARKETPLACE")
    schema = os.environ.get("RAW_SCHEMA", "RAW").upper()
    con = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"], user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"], role=os.environ.get("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"))
    cur = con.cursor()
    cur.execute(f"create database if not exists {database}")
    cur.execute(f"create schema if not exists {database}.{schema}")
    cur.execute(f"create schema if not exists {database}.ANALYTICS")
    cur.execute(f"use schema {database}.{schema}")

    for table, file in TABLES.items():
        t0 = time.time()
        df = pd.read_csv(Path(raw_dir) / file)
        df.columns = [c.upper() for c in df.columns]
        cur.execute(f"drop table if exists {table}")
        ok, _, rows, _ = write_pandas(con, df, table, auto_create_table=True, quote_identifiers=False,
                                      use_logical_type=True)
        print(f"{table:22s} {rows:>9,} rows  {'ok' if ok else 'FAILED'}  ({time.time() - t0:.1f}s)")
    cur.close()
    con.close()
    print(f"Done. Raw tables are in {database}.{schema}. Next: cd dbt && dbt build --target snowflake --profiles-dir .")


if __name__ == "__main__":
    main()
