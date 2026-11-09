-- Regional view by customer state.
select
    customer_state                                                             as state,
    any_value(customer_region)                                                 as region,
    count(*)                                                                   as orders,
    sum(gmv)                                                                   as gmv,
    sum(gmv) / count(*)                                                        as avg_order_value,
    sum(freight) / nullif(sum(gmv), 0)                                         as freight_share,
    1 - avg(case when is_late then 1.0 when is_delivered then 0.0 end)          as on_time_rate,
    avg(delivery_days)                                                         as avg_delivery_days,
    avg(promised_days)                                                         as avg_promised_days,
    avg(review_score)                                                          as avg_review,
    avg(case when is_low_review then 1.0 when review_score is not null then 0.0 end) as low_review_rate
from {{ ref('fct_orders') }}
where in_analysis_period
group by 1
