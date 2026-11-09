-- Monthly GMV must add up to the order-level total for the analysis period.
with a as (select sum(gmv) g from {{ ref('mart_monthly_kpis') }}),
     b as (select sum(gmv) g from {{ ref('fct_orders') }} where in_analysis_period)
select * from a, b where abs(a.g - b.g) > 0.01
