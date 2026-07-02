-- customer_key_not_null [error]
-- Every mart row must have a customer identifier.
select * from mart_customer_mrr where customer_id is null;

-- mrr_non_negative [error]
-- MRR should not be negative after successful payment filtering.
select * from mart_customer_mrr where mrr_amount < 0;

-- one_row_per_customer_month [error]
-- The mart grain is one row per customer per month.
select customer_id, revenue_month, count(*) from mart_customer_mrr group by 1, 2 having count(*) > 1;
