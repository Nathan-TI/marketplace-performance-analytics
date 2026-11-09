-- An order can't be delivered before it was purchased.
select order_id from {{ ref('fct_orders') }} where delivered_at < purchased_at
