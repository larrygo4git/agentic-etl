# Agentic ETL Copilot Interview Explanation

## 1. Project Goal

Agentic ETL Copilot converts a business data request into runnable ETL assets. The example request is:

> Create a daily customer MRR pipeline from Salesforce account data and Stripe payment data.

The goal is not just to generate SQL. The goal is to simulate an agent that can understand intent, inspect metadata, propose a pipeline plan, generate implementation files, validate assumptions, and surface risks for human review.

## 2. Why This Is Agentic

The workflow is broken into reasoning steps:

1. Understand the natural language request.
2. Inspect the metadata catalog.
3. Infer sources, target table, grain, join keys, schedule, and transformations.
4. Generate dbt models, Airflow DAG, and quality checks.
5. Validate the plan and identify warnings or open questions.
6. Write a reviewable artifact set.

In a production version, each step could be backed by an LLM tool call. In this prototype, the steps are deterministic so the project is easy to run during interviews.

## 3. Architecture

```text
User request
  -> metadata loader
  -> planner
  -> generator
  -> validator
  -> generated ETL assets
```

### Metadata Loader

`src/etl_copilot/metadata.py` loads a JSON catalog that represents warehouse metadata. It infers semantic tags such as:

- `identifier`
- `money`
- `currency`
- `status`
- `time`
- `email`

This mimics what a real copilot would do by querying information schema, data catalogs, dbt metadata, or sample rows.

### Planner

`src/etl_copilot/planner.py` converts natural language into a `PipelineSpec`.

The spec includes:

- pipeline name
- source tables
- target table
- grain
- join keys
- transformations
- quality checks
- assumptions
- open questions

This is the main planning step. It is the bridge between a vague business request and concrete engineering work.

### Generator

`src/etl_copilot/generator.py` turns the `PipelineSpec` into files:

- dbt staging models
- dbt mart model
- dbt schema tests
- Airflow DAG
- custom SQL quality checks
- markdown pipeline plan

The generated mart uses an incremental dbt model and a unique key at `customer_id, revenue_month`.

### Validator

`src/etl_copilot/validator.py` checks for likely implementation risks before deployment.

For example, it detects that `stripe.charges.amount` is probably stored in cents because the column description says "Payment amount in cents" and sample values are large. It emits a warning recommending normalization.

This is important because many ETL bugs are semantic rather than syntactic.

## 4. Demo Flow

Run:

```bash
cd agentic-etl-copilot
PYTHONPATH=src python3 -m etl_copilot.cli \
  --metadata examples/metadata/ecommerce_schema.json \
  --request examples/requests/customer_mrr.txt \
  --output generated/customer_mrr
```

Then open:

- `generated/customer_mrr/PIPELINE_PLAN.md`
- `generated/customer_mrr/dbt/models/marts/mart_customer_mrr.sql`
- `generated/customer_mrr/airflow/dags/customer_mrr_pipeline.py`
- `generated/customer_mrr/quality/custom_checks.sql`

## 5. What To Say In An Interview

I would describe the project like this:

> I built an agentic ETL Copilot prototype that translates a natural language analytics goal into reviewable data pipeline assets. It inspects warehouse metadata, infers relevant source tables and join keys, creates a structured pipeline specification, generates dbt and Airflow code, and runs validation checks to surface assumptions and risks before deployment.

Then emphasize:

- It is metadata-aware, not just prompt-to-SQL.
- It generates a full pipeline, not one query.
- It includes quality checks and validation warnings.
- It is human-in-the-loop: generated files are reviewable before deployment.
- The design can be extended with real LLM calls, real warehouse connectors, and CI/CD integration.

## 6. Production Extensions

The next production steps would be:

- Add connectors for Snowflake, BigQuery, Postgres, dbt Cloud, and Airflow.
- Replace deterministic heuristics with an LLM planner using tool calls.
- Add sample-data profiling for null rates, uniqueness, distributions, and freshness.
- Add repair loops that run `dbt compile` and fix errors.
- Open a pull request with generated assets.
- Store metadata and lineage in a graph database.
- Add approval gates for deployment.

## 7. Limitations

This prototype does not deploy anything. It also does not execute dbt or Airflow. That is intentional for an interview-friendly MVP: the focus is on architecture, reasoning flow, generated artifacts, and explainability.
