-- Commercial view by product category, with growth: Jan-Aug 2018 vs Jan-Aug 2017.
with i as (select * from {{ ref('fct_order_items') }} where in_analysis_period),
agg as (
    select
        category,
        count(*)                                                               as items,
        count(distinct order_id)                                               as orders,
        sum(price)                                                             as gmv,
        avg(price)                                                             as avg_price,
        sum(freight) / nullif(sum(price), 0)                                   as freight_share,
        avg(review_score)                                                      as avg_review,
        avg(case when is_late then 1.0 when is_delivered then 0.0 end)          as late_rate,
        sum(case when purchase_date between date '2018-01-01' and date '2018-08-31' then price else 0 end) as gmv_2018_ytd,
        sum(case when purchase_date between date '2017-01-01' and date '2017-08-31' then price else 0 end) as gmv_2017_ytd
    from i
    group by 1
)
select
    *,
    gmv / sum(gmv) over ()                                                     as gmv_share,
    case when gmv_2017_ytd >= 5000 then gmv_2018_ytd / gmv_2017_ytd - 1 end     as gmv_growth_yoy
from agg
