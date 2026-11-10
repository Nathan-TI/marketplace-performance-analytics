# Running the warehouse on Snowflake

The same dbt project runs on DuckDB (local, CI) and on Snowflake. Database-specific syntax is handled by the macros in `dbt/macros/helpers.sql`.

**Time needed:** about 45 minutes. A free Snowflake trial is enough.

## 1. Create a Snowflake trial

1. Go to **signup.snowflake.com**. Choose the **Standard** edition, cloud **AWS**, and the region nearest to you (for example *Europe (Frankfurt)*).
2. Confirm your email and set a username and password.
3. In Snowsight (the web interface), click your name at the bottom left, then **Account → View account details**. Copy the **Account identifier** (it looks like `ABCDEFG-XY12345`).

## 2. Install and configure (Windows PowerShell)

Open PowerShell in the project folder:

```powershell
pip install -r requirements.txt -r requirements-snowflake.txt
$env:SNOWFLAKE_ACCOUNT  = "ABCDEFG-XY12345"
$env:SNOWFLAKE_USER     = "your_username"
$env:SNOWFLAKE_PASSWORD = "your_password"
```

## 3. Load the raw data (about 5 minutes)

```powershell
python scripts/download_data.py
python scripts/load_snowflake.py
```

The script creates the database `MARKETPLACE` with schemas `RAW` and `ANALYTICS`. It then loads 9 tables, about 1.56 million rows, using `write_pandas`, which stages the files as Parquet and loads them with `COPY INTO`.

## 4. Build and test the models in Snowflake

```powershell
cd dbt
dbt build --target snowflake --profiles-dir .
```

**Expected result:** `PASS=62 WARN=0 ERROR=0`. That covers 23 models and views plus 39 data tests, all running in Snowflake.

## 5. Check the results in Snowsight

Open a worksheet and run:

```sql
use warehouse COMPUTE_WH;
select count(*) as orders, round(sum(gmv)) as gmv
from MARKETPLACE.ANALYTICS.FCT_ORDERS where in_analysis_period;     -- 99,092 orders, R$13,541,7xx

select delivery_bucket, round(avg_review, 2) as avg_review
from MARKETPLACE.ANALYTICS.MART_REVIEW_DRIVERS order by 1;          -- 4.31 down to 1.70

select * from MARKETPLACE.ANALYTICS.MART_DATA_QUALITY;
```

**Take screenshots** of the dbt result and these queries. They're useful evidence in interviews.

## 6. Optional: connect Tableau Desktop to Snowflake

In Tableau Desktop, choose **Connect → Snowflake**. Enter the server `<account identifier>.snowflakecomputing.com`, warehouse `COMPUTE_WH`, database `MARKETPLACE` and schema `ANALYTICS`. Then follow `tableau/TABLEAU_BUILD_GUIDE.md` using `FCT_ORDERS` in place of `orders.csv`.

Tableau Public can't connect to Snowflake; use the CSV extracts there instead.

## Cost and clean-up

The trial includes free credits. This project uses a small fraction of them on an X-Small warehouse, which suspends automatically when idle.

To remove everything:

```sql
drop database MARKETPLACE;
```
