"""Checks on the built warehouse, the Tableau extracts and the dashboard. Run after ./run_all.sh."""
from pathlib import Path
import json
import re

import duckdb
import pandas as pd
import pytest

DB = Path("data/warehouse.duckdb")
pytestmark = pytest.mark.skipif(not DB.exists(), reason="run ./run_all.sh first")


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect(str(DB), read_only=True)
    yield c
    c.close()


def one(con, sql):
    return con.sql(sql).fetchall()[0][0]


def test_every_order_counted_once(con):
    assert one(con, "select count(*) from fct_orders") == one(con, "select count(distinct order_id) from fct_orders") == 99441


def test_analysis_period_is_20_complete_months(con):
    assert one(con, "select count(*) from mart_monthly_kpis") == 20
    assert one(con, "select min(month) from mart_monthly_kpis").strftime("%Y-%m") == "2017-01"


def test_item_gmv_reconciles_with_orders(con):
    a = one(con, "select sum(price) from fct_order_items")
    b = one(con, "select sum(gmv) from fct_orders")
    assert abs(a - b) < 0.01


def test_late_deliveries_get_lower_ratings(con):
    r = dict(con.sql("select delivery_bucket, avg_review from mart_review_drivers").fetchall())
    assert r["2. On time"] > r["3. 1-3 days late"] > r["4. 4-7 days late"] > r["5. 8+ days late"]


def test_seller_status_thresholds(con):
    bad = one(con, """select count(*) from mart_seller_scorecard
                     where status = 'Performing well' and (orders < 20 or late_rate >= 0.15 or avg_review < 3.8)""")
    assert bad == 0


def test_tableau_csvs_match_warehouse(con):
    orders = pd.read_csv("tableau/data/orders.csv")
    assert len(orders) == 99441
    assert "Customer State" in orders.columns and "GMV" in orders.columns
    gmv = orders.loc[orders["In Analysis Period"], "GMV"].sum()
    assert abs(gmv - one(con, "select sum(gmv) from fct_orders where in_analysis_period")) < 1


def test_hyper_extract_has_all_tables():
    pytest.importorskip("tableauhyperapi")
    from tableauhyperapi import Connection, HyperProcess, Telemetry
    path = Path("tableau/marketplace_analytics.hyper")
    if not path.exists():
        pytest.skip("hyper not built")
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as h, Connection(h.endpoint, str(path)) as c:
        names = {t.name.unescaped for t in c.catalog.get_table_names("Extract")}
        assert {"Orders", "Order Items", "Seller Scorecard", "Monthly KPIs"} <= names
        assert c.execute_scalar_query('SELECT COUNT(*) FROM "Extract"."Orders"') == 99441


def test_dashboard_data_matches_warehouse(con):
    html = Path("docs/index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
    assert sum(r["o"] for r in data["state_cube"]) == one(con, "select count(*) from fct_orders where in_analysis_period")
    assert abs(sum(r["g"] for r in data["state_cube"]) - one(con, "select sum(gmv) from fct_orders where in_analysis_period")) < 1
