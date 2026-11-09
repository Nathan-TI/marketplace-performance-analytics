select
    order_id,
    customer_id,
    order_status,
    cast(order_purchase_timestamp as timestamp)       as purchased_at,
    cast(order_approved_at as timestamp)              as approved_at,
    cast(order_delivered_carrier_date as timestamp)   as handed_to_carrier_at,
    cast(order_delivered_customer_date as timestamp)  as delivered_at,
    cast(order_estimated_delivery_date as timestamp)  as estimated_delivery_at,
    cast(order_purchase_timestamp as date)            as purchase_date,
    date_trunc('month', cast(order_purchase_timestamp as date)) as purchase_month,
    cast(order_purchase_timestamp as date) between cast('{{ var("analysis_start") }}' as date)
                                               and cast('{{ var("analysis_end") }}' as date) as in_analysis_period
from {{ source('olist', 'orders') }}
