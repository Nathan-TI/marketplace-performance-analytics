select
    order_id,
    payment_sequential   as payment_number,
    payment_type,
    payment_installments as installments,
    cast(payment_value as double) as amount
from {{ source('olist', 'order_payments') }}
where payment_type <> 'not_defined'
