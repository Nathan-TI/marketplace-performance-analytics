select
    order_id,
    order_item_id                              as item_number,
    product_id,
    seller_id,
    cast(shipping_limit_date as timestamp)     as shipping_limit_at,
    cast(price as double)                      as price,
    cast(freight_value as double)              as freight
from {{ source('olist', 'order_items') }}
