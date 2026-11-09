-- Seller management: one row per seller with performance, tier and a follow-up flag.
with i as (select * from {{ ref('fct_order_items') }} where in_analysis_period),
orders_by_seller as (
    select seller_id, order_id,
           any_value(is_late) as is_late, any_value(is_delivered) as is_delivered, any_value(is_canceled) as is_canceled,
           any_value(review_score) as review_score, sum(price) as gmv, count(*) as items, min(purchase_month) as month
    from i group by 1, 2
),
dispatch as (
    select o.main_seller_id as seller_id,
           avg(case when o.seller_dispatch_late then 1.0 when o.seller_dispatch_late is not null then 0.0 end) as dispatch_late_rate
    from {{ ref('fct_orders') }} o where in_analysis_period group by 1
),
agg as (
    select
        seller_id,
        count(*)                                                               as orders,
        sum(items)                                                             as items,
        sum(gmv)                                                               as gmv,
        avg(review_score)                                                      as avg_review,
        avg(case when review_score <= 2 then 1.0 when review_score is not null then 0.0 end) as low_review_rate,
        avg(case when is_late then 1.0 when is_delivered then 0.0 end)          as late_rate,
        avg(case when is_canceled then 1.0 else 0.0 end)                       as cancel_rate,
        count(distinct month)                                                  as active_months,
        max(month)                                                             as last_active_month
    from orders_by_seller
    group by 1
),
ranked as (
    select a.*, d.dispatch_late_rate, s.state, s.region, s.city,
           percent_rank() over (order by a.gmv) as gmv_pct_rank
    from agg a
    left join dispatch d using (seller_id)
    left join {{ ref('dim_sellers') }} s using (seller_id)
)
select
    *,
    case when gmv_pct_rank >= 0.9 then '1. Top 10%'
         when gmv_pct_rank >= 0.5 then '2. Core'
         else '3. Long tail' end                                               as tier,
    case
        when orders < 20 then 'Too few orders to assess'
        when late_rate >= 0.15 and avg_review < 3.8 then 'At risk: late deliveries and low ratings'
        when late_rate >= 0.15 then 'Watch: late deliveries'
        when avg_review < 3.8 then 'Watch: low ratings'
        else 'Performing well'
    end                                                                        as status
from ranked
