# Generated Pipeline Plan

## Intent
Create a daily customer MRR pipeline.

Use Salesforce account data and Stripe payment data. The target should be a customer-month revenue mart with one row per customer per month. Only successful payments should count as revenue. Add quality checks for missing customer ids, negative revenue, duplicate customer-month rows, and suspicious amount units.

## Target
- Pipeline: `customer_mrr_pipeline`
- Target table: `mart_customer_mrr`
- Grain: one row per customer per revenue month
- Schedule: `0 2 * * *`

## Sources
- `salesforce.accounts`
- `stripe.charges`

## Join Keys
- `salesforce.accounts` -> `customer_id`
- `stripe.charges` -> `customer_id`

## Transformations
- stage_customers: Normalize customer/account fields into a stable staging model.
  SQL hint: `select customer/account identifiers, email, lifecycle status, and timestamps`
- stage_payments: Keep succeeded payments and normalize amount and currency fields.
  SQL hint: `filter payment status to succeeded and convert cents to major currency units when needed`
- build_customer_mrr: Aggregate successful payments to customer-month grain.
  SQL hint: `date_trunc payment timestamp to month, group by customer, and sum normalized amount`

## Quality Checks
- customer_key_not_null (error): Every mart row must have a customer identifier.
- mrr_non_negative (error): MRR should not be negative after successful payment filtering.
- one_row_per_customer_month (error): The mart grain is one row per customer per month.

## Assumptions
- Payment amounts are stored in minor units when the source column description mentions cents.
- Only succeeded payments are included in revenue metrics.
- The first MVP generates dbt SQL and an Airflow DAG rather than deploying them automatically.

## Open Questions
- Should the mart convert all currencies to one reporting currency?
- Is email allowed as a fallback join key when customer_id is missing?
