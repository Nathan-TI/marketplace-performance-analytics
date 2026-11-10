-- Order grain: everything management asks about one order (value, delivery, satisfaction, customer).
with o as (select * from {{ ref('stg_orders') }}),
c as (select * from {{ ref('stg_customers') }}),
it as (select * from {{ ref('int_order_items') }}),
pay as (select * from {{ ref('int_order_payments') }}),
r as (select * from {{ ref('stg_reviews') }}),
s as (select * from {{ ref('stg_sellers') }}),
g as (select * from {{ ref('stg_geolocation') }}),

base as (
    select
        o.order_id,
        o.customer_id,
        c.customer_unique_id,
        c.state                                   as customer_state,
        {{ state_region('c.state') }}             as customer_region,
        c.city                                    as customer_city,
        o.purchased_at,
        o.purchase_date,
        o.purchase_month,
        o.in_analysis_period,
        o.order_status,
        o.order_status = 'delivered' and o.delivered_at is not null      as is_delivered,
        o.order_status in ('canceled', 'unavailable')                    as is_canceled,
        coalesce(it.items, 0)                     as items,
        coalesce(it.gmv, 0)                       as gmv,
        coalesce(it.freight, 0)                   as freight,
        coalesce(it.gmv, 0) + coalesce(it.freight, 0) as order_value,
        pay.payment_total,
        pay.payment_type,
        pay.installments,
        it.seller_count,
        it.main_seller_id,
        s.state                                   as seller_state,
        it.main_category,
        o.approved_at,
        o.handed_to_carrier_at,
        o.delivered_at,
        o.estimated_delivery_at,
        it.shipping_limit_at,
        r.review_score,
        r.has_comment                             as review_has_comment,
        {{ haversine_km('gc.lat', 'gc.lng', 'gs.lat', 'gs.lng') }} as distance_km
    from o
    left join c  on o.customer_id = c.customer_id
    left join it on o.order_id = it.order_id
    left join pay on o.order_id = pay.order_id
    left join r  on o.order_id = r.order_id
    left join s  on it.main_seller_id = s.seller_id
    left join g gc on c.zip_prefix = gc.zip_prefix
    left join g gs on s.zip_prefix = gs.zip_prefix
)

select
    *,
    round({{ diff('hour', 'purchased_at', 'delivered_at') }} / 24.0, 1)            as delivery_days,
    round({{ diff('hour', 'purchased_at', 'estimated_delivery_at') }} / 24.0, 1)   as promised_days,
    {{ diff('day', 'cast(estimated_delivery_at as date)', 'cast(delivered_at as date)') }} as days_vs_promise,
    case when is_delivered then cast(delivered_at as date) > cast(estimated_delivery_at as date) end as is_late,
    case
        when not is_delivered then 'Not delivered'
        when {{ diff('day', 'cast(estimated_delivery_at as date)', 'cast(delivered_at as date)') }} <= -7 then '1. 7+ days early'
        when {{ diff('day', 'cast(estimated_delivery_at as date)', 'cast(delivered_at as date)') }} <= 0  then '2. On time'
        when {{ diff('day', 'cast(estimated_delivery_at as date)', 'cast(delivered_at as date)') }} <= 3  then '3. 1-3 days late'
        when {{ diff('day', 'cast(estimated_delivery_at as date)', 'cast(delivered_at as date)') }} <= 7  then '4. 4-7 days late'
        else '5. 8+ days late'
    end                                                                       as delivery_bucket,
    case when handed_to_carrier_at is not null then handed_to_carrier_at > shipping_limit_at end as seller_dispatch_late,
    review_score <= 2                                                         as is_low_review,
    review_score = 5                                                          as is_five_star,
    row_number() over (partition by customer_unique_id order by purchased_at, order_id) as customer_order_number
from base
