{{ config(materialized='view') }}

select
    amount,
    charge_id,
    currency,
    customer_id,
    paid_at,
    status
from {{ source('stripe', 'charges') }}
