-- One row per order: basket size, value, and the seller/category carrying the largest share of the order.
with i as (
    select i.*, p.category
    from {{ ref('stg_order_items') }} i
    left join {{ ref('stg_products') }} p using (product_id)
),
ranked as (
    select *, row_number() over (partition by order_id order by price desc, item_number) as rn from i
)
select
    order_id,
    count(*)                                        as items,
    sum(price)                                      as gmv,
    sum(freight)                                    as freight,
    count(distinct seller_id)                       as seller_count,
    max(case when rn = 1 then seller_id end)        as main_seller_id,
    max(case when rn = 1 then category end)         as main_category,
    min(shipping_limit_at)                          as shipping_limit_at
from ranked
group by order_id
