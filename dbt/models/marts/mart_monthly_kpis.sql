-- Executive trend: one row per month in the analysis period.
with o as (select * from {{ ref('fct_orders') }} where in_analysis_period),
m as (
    select
        purchase_month                                                         as month,
        count(*)                                                               as orders,
        sum(gmv)                                                               as gmv,
        sum(freight)                                                           as freight,
        sum(gmv) / count(*)                                                    as avg_order_value,
        count(distinct customer_unique_id)                                     as customers,
        sum(case when customer_order_number = 1 then 1 else 0 end)             as new_customer_orders,
        sum(case when customer_order_number > 1 then 1 else 0 end)             as repeat_orders,
        avg(case when is_canceled then 1.0 else 0.0 end)                       as cancel_rate,
        avg(case when is_late then 1.0 when is_delivered then 0.0 end)          as late_rate,
        avg(delivery_days)                                                     as avg_delivery_days,
        avg(review_score)                                                      as avg_review,
        avg(case when is_low_review then 1.0 when review_score is not null then 0.0 end) as low_review_rate
    from o
    group by 1
)
select
    *,
    1 - late_rate                                                              as on_time_rate,
    gmv / lag(gmv) over (order by month) - 1                                   as gmv_growth_mom
from m
order by month
