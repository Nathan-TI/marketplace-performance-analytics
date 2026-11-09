-- Item grain: for category and seller analysis, with the order's delivery and review outcome attached.
select
    i.order_id,
    i.item_number,
    i.product_id,
    p.category,
    i.seller_id,
    s.state                    as seller_state,
    i.price,
    i.freight,
    o.purchase_date,
    o.purchase_month,
    o.in_analysis_period,
    o.customer_state,
    o.customer_region,
    o.order_status,
    o.is_delivered,
    o.is_canceled,
    o.is_late,
    o.delivery_days,
    o.review_score,
    o.is_low_review
from {{ ref('stg_order_items') }} i
join {{ ref('fct_orders') }} o using (order_id)
left join {{ ref('stg_products') }} p using (product_id)
left join {{ ref('stg_sellers') }} s using (seller_id)
