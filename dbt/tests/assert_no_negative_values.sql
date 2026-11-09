select order_id from {{ ref('fct_orders') }} where gmv < 0 or freight < 0 or payment_total < 0
