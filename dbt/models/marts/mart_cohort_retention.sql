-- Customer retention: share of each first-purchase cohort that ordered again N months later.
with o as (select customer_unique_id, purchase_month from {{ ref('fct_orders') }} where in_analysis_period),
first as (select customer_unique_id, min(purchase_month) as cohort_month from o group by 1),
activity as (
    select distinct f.cohort_month, o.customer_unique_id,
           {{ diff('month', 'f.cohort_month', 'o.purchase_month') }} as months_since
    from o join first f using (customer_unique_id)
),
sizes as (select cohort_month, count(*) as cohort_size from first group by 1)
select
    a.cohort_month,
    a.months_since,
    s.cohort_size,
    count(*)                                   as active_customers,
    count(*) * 1.0 / s.cohort_size             as retention_rate
from activity a join sizes s using (cohort_month)
group by 1, 2, 3
order by 1, 2
