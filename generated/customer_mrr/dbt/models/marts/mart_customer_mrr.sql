{{ config(materialized='incremental', unique_key=['customer_id', 'revenue_month']) }}

with customers as (
    select
        customer_id,
        email,
        created_at as customer_created_at
    from {{ ref('stg_salesforce_accounts') }}
),

payments as (
    select
        customer_id,
        date_trunc('month', paid_at) as revenue_month,
        case
            when amount >= 1000 then amount / 100.0
            else amount
        end as normalized_amount,
        currency
    from {{ ref('stg_stripe_charges') }}
    where status = 'succeeded'
    {% if is_incremental() %}
      and paid_at >= (select coalesce(max(revenue_month), '1900-01-01') from {{ this }})
    {% endif %}
),

monthly_revenue as (
    select
        customer_id,
        revenue_month,
        sum(normalized_amount) as mrr_amount,
        min(currency) as currency
    from payments
    group by 1, 2
)

select
    monthly_revenue.customer_id,
    customers.email,
    monthly_revenue.revenue_month,
    monthly_revenue.mrr_amount,
    monthly_revenue.currency,
    current_timestamp as loaded_at
from monthly_revenue
left join customers
    on monthly_revenue.customer_id = customers.customer_id
