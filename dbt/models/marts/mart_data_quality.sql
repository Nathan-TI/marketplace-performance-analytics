-- Data-quality checks on the raw extract, so the dashboard can state its own limitations.
with o as (select * from {{ ref('fct_orders') }}),
raw_reviews as (select count(*) as n, count(distinct order_id) as orders from {{ source('olist', 'order_reviews') }})
select 'Orders outside the analysis period (incomplete months)' as check_name, 'info' as severity, count(*) as records
from o where not in_analysis_period
union all select 'Delivered orders with no delivery date', 'warning', count(*) from {{ ref('stg_orders') }} where order_status = 'delivered' and delivered_at is null
union all select 'Orders with no review', 'info', count(*) from o where review_score is null
union all select 'Duplicate reviews removed (kept latest per order)', 'info', (select n - orders from raw_reviews)
union all select 'Orders with no items', 'warning', count(*) from o where items = 0
union all select 'Products with no category', 'warning', count(*) from {{ ref('stg_products') }} where category = 'unknown'
union all select 'Payment total differs from items + freight by more than 1 BRL', 'warning', count(*) from o where items > 0 and abs(payment_total - order_value) > 1
union all select 'Orders with no location match (distance unknown)', 'info', count(*) from o where distance_km is null
