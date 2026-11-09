-- One row per person (customer_unique_id), with lifetime behaviour.
select
    customer_unique_id,
    any_value(customer_state)                      as state,
    any_value(customer_region)                     as region,
    any_value(customer_city)                       as city,
    min(purchase_month)                            as first_order_month,
    count(*)                                       as orders,
    sum(gmv)                                       as lifetime_gmv,
    count(*) > 1                                   as is_repeat_customer,
    avg(review_score)                              as avg_review
from {{ ref('fct_orders') }}
group by customer_unique_id
