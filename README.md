# Marketplace Performance Analytics

![build](https://github.com/Nathan-TI/marketplace-performance-analytics/actions/workflows/ci.yml/badge.svg)

An end-to-end data engineering and analytics project on **1.55 million rows of real e-commerce data**: from raw public tables to a tested dbt warehouse that runs on **Snowflake** and DuckDB, Tableau extracts, and an interactive management dashboard.

**[Open the live dashboard →](https://nathan-ti.github.io/marketplace-performance-analytics/)** · **[Data model documentation (dbt) →](https://nathan-ti.github.io/marketplace-performance-analytics/dbt-docs.html)** · **[Tableau build guide →](tableau/TABLEAU_BUILD_GUIDE.md)**

![Dashboard screenshot](docs/screenshot.png)

## The business problem

A Brazilian online marketplace connects thousands of small sellers with customers across the country. Management needs to know:

| Stakeholder | Question | Where it is answered |
|---|---|---|
| Senior management | Are we growing, and what should we do next? | Executive overview: KPIs, trends, recommended actions |
| Operations / logistics | Are orders arriving on time, and where are the problems? | Delivery & operations: on-time trend, actual vs promised days, state map |
| Customer experience / marketing | Why do customers give low ratings, and do they come back? | Customer experience: rating drivers, lowest-rated categories, retention cohorts |
| Seller management | Which sellers need follow-up? | Seller performance: scorecard, late rate vs rating, status |

## Key findings (Jan 2017 – Aug 2018)

- **R$13.5M GMV from 99,092 orders.** Sales grew 137% year on year (Jan–Aug 2018 vs 2017), but fell 12% in Jun–Aug 2018 compared with Mar–May.
- **Late delivery is the main cause of low ratings.** Orders delivered early average 4.31 stars; orders more than a week late average 1.70, and 79% of them receive 1–2 stars.
- **Delivery estimates are very conservative.** Orders arrive in 12.5 days on average, but customers are promised 23.7.
- **The Northeast is underserved.** It averages 20.0 days to deliver against 10.7 in the Southeast, and has an 87% on-time rate.
- **Retention is the largest growth opportunity.** Only 3.1% of customers ever place a second order.
- **Seller quality is concentrated.** 688 sellers with consistently good results generate 72.5% of GMV; 34 are at risk and 94 are on a watch list.
- **Peaks strain operations.** On-time delivery fell to 88% in November 2017 (Black Friday) and to 81–86% in February–March 2018, and ratings fell with it.

## Architecture

```
GitHub (public CSVs, 9 tables)
   │  scripts/download_data.py
   ▼
data/raw/*.csv ──► dbt (DuckDB) ──────────────────────────────────────────┐
                    staging (9 views)   clean types, dedupe reviews,       │
                                        translate categories, geo centroids│
                    intermediate        order-level payments and items     │
                    marts               fct_orders · fct_order_items       │
                                        dim_customers · dim_sellers         │
                                        dim_products · dim_date             │
                                        KPI marts (monthly, state, category,│
                                        seller scorecard, review drivers,   │
                                        retention cohorts, data quality)    │
                    62 data tests                                           │
   ┌────────────────────────────────────────────────────────────────────────┘
   ├─► scripts/export_tableau.py ──► tableau/marketplace_analytics.hyper + tableau/data/*.csv
   └─► scripts/build_dashboard.py ─► docs/index.html (GitHub Pages)
```

## Data model

**Star schema** at two grains:
- **`fct_orders`** (one row per order): value, freight, payment, delivery times against the promise, delivery outcome, review score, the customer's order number, and the distance from seller to customer.
- **`fct_order_items`** (one row per item): category and seller analysis.
- **Dimensions:** customers (by `customer_unique_id`, so repeat buyers are identified correctly), sellers, products and date.

**Data-quality handling** (also shown on the dashboard's *Data & method* page):

| Issue | Records | Handling |
|---|---|---|
| Incomplete months (Sep–Dec 2016, Sep–Oct 2018) | 349 orders | Excluded from KPIs through `in_analysis_period` |
| Duplicate reviews for the same order | 551 | Most recent review kept |
| Orders with no items (cancelled before fulfilment) | 775 | Kept, flagged; excluded from payment reconciliation |
| Products with no category | 610 | Labelled `unknown` |
| Payment total ≠ items + freight (> R$1) | 312 | Flagged; reconciliation test warns above 1% |
| Geolocation points outside Brazil | n/a | Filtered before computing zip centroids |

## Tableau

`tableau/` contains everything needed to build the dashboard in **Tableau Public** (free) or Tableau Desktop:

- `marketplace_analytics.hyper`: Tableau's native extract format, with 9 tables, generated with the Tableau Hyper API.

> **Note:** the row-level extracts (`tableau/data/orders.csv`, `tableau/data/order_items.csv`) and `tableau/marketplace_analytics.hyper` are not committed because of their size. Run `./run_all.sh` (or `python scripts/export_tableau.py`) to regenerate them locally.
- `data/*.csv`: the same tables as CSV, with readable column names such as "Customer State".
- `TABLEAU_BUILD_GUIDE.md`: every calculated field, worksheet, dashboard layout, colour and publishing step.

## Run it

```bash
pip install -r requirements.txt
./run_all.sh        # download data → dbt build + 62 tests → Tableau extracts → dashboard (≈1 minute)
pytest -q           # 8 checks: reconciliation, extracts, dashboard data
```

**On Snowflake:** `scripts/load_snowflake.py` loads the raw tables, then `dbt build --target snowflake` builds and tests the same models. Database-specific SQL (date differences, date spine, labels) is handled by dispatch macros. Full steps are in [SNOWFLAKE.md](SNOWFLAKE.md).

## Project structure

```
scripts/
  download_data.py     fetches the 9 public CSVs
  load_snowflake.py    loads raw tables into Snowflake (write_pandas / COPY INTO)
  export_tableau.py    marts → .hyper + CSV
  build_dashboard.py   marts → interactive HTML dashboard
dbt/models/
  staging/             9 cleaned source views
  intermediate/        order-level payments and items
  marts/               facts, dimensions and KPI marts
dbt/tests/             reconciliation and logic tests
tableau/               extracts and build guide
docs/                  dashboard (GitHub Pages) and dbt docs
tests/                 pytest checks on outputs
```

## Skills demonstrated

SQL · Snowflake · dbt (staging/marts, tests, cross-database macros, docs) · ELT pipelines · dimensional modelling · DuckDB · Python (pandas) · Tableau and Hyper API · KPI design for management · data-quality management · dashboard UX · GitHub Actions CI

## Data source and licence

Olist, *Brazilian E-Commerce Public Dataset* (real, anonymised orders, 2016–2018), published on GitHub (`olist/work-at-olist-data`) and Kaggle under **CC BY-NC-SA 4.0**. Code is MIT licensed; derived data follows the source licence.

## Author

Nathan Tibebe, data analyst. [LinkedIn](https://www.linkedin.com/in/nathan-tibebe-30026a19a/) · [Beneficiary deduplication project](https://github.com/Nathan-TI/beneficiary-dedup-pipeline)
