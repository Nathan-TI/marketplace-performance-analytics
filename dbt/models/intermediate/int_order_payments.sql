-- One row per order: total paid, the payment type that carried the largest amount, and instalments.
with p as (select * from {{ ref('stg_payments') }}),
ranked as (
    select *, row_number() over (partition by order_id order by amount desc, payment_number) as rn from p
)
select
    order_id,
    sum(amount)                                     as payment_total,
    max(case when rn = 1 then payment_type end)     as payment_type,
    max(installments)                               as installments,
    count(*)                                        as payment_count
from ranked
group by order_id
