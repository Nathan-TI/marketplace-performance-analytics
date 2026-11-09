-- Most orders' payments should match items + freight. Warn if more than 1% don't.
{{ config(severity='warn') }}
select count(*) as mismatched
from {{ ref('fct_orders') }}
where items > 0 and abs(payment_total - order_value) > 1
having count(*) > 0.01 * (select count(*) from {{ ref('fct_orders') }})
