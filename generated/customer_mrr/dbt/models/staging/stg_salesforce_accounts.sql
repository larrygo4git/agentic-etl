{{ config(materialized='view') }}

select
    account_id,
    created_at,
    customer_id,
    email,
    lifecycle_status,
    updated_at
from {{ source('salesforce', 'accounts') }}
where created_at is not null
