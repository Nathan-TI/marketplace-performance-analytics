-- Why customers give low ratings: review score by delivery outcome.
select
    delivery_bucket,
    count(*)                                                                   as orders,
    avg(review_score)                                                          as avg_review,
    avg(case when is_low_review then 1.0 when review_score is not null then 0.0 end) as low_review_rate,
    avg(case when is_five_star then 1.0 when review_score is not null then 0.0 end)  as five_star_rate
from {{ ref('fct_orders') }}
where in_analysis_period and review_score is not null
group by 1
order by 1
