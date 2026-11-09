-- customer_id is per order; customer_unique_id identifies the person across orders.
select
    customer_id,
    customer_unique_id,
    lpad(cast(customer_zip_code_prefix as varchar), 5, '0') as zip_prefix,
    customer_city            as city,
    upper(customer_state)    as state
from {{ source('olist', 'customers') }}
