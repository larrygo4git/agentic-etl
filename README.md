# Agentic ETL Copilot

A runnable interview prototype that turns a natural language analytics request into production-style ETL assets.

The demo request asks the copilot to build a daily customer MRR pipeline from Salesforce account data and Stripe payment data. The system inspects metadata, creates a pipeline plan, generates dbt and Airflow files, and reports validation findings.

## What It Demonstrates

- Natural language to structured pipeline specification
- Metadata-aware source and join-key inference
- dbt staging and mart SQL generation
- Airflow orchestration generation
- Data quality test generation
- Agentic validation loop with assumptions, warnings, and open questions

## Run

```bash
cd agentic-etl-copilot
PYTHONPATH=src python3 -m etl_copilot.cli \
  --metadata examples/metadata/ecommerce_schema.json \
  --request examples/requests/customer_mrr.txt \
  --output generated/customer_mrr
```

## Inspect The Catalog

```bash
PYTHONPATH=src python3 -m etl_copilot.cli --show-catalog
```

## Test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

The prototype uses only the Python standard library.

## Generated Assets

The demo writes:

- `dbt/models/staging/*.sql`
- `dbt/models/staging/sources.yml`
- `dbt/models/marts/mart_customer_mrr.sql`
- `dbt/models/marts/schema.yml`
- `airflow/dags/customer_mrr_pipeline.py`
- `quality/custom_checks.sql`
- `PIPELINE_PLAN.md`

## Interview Angle

This is intentionally built as a transparent prototype rather than a black-box chatbot. Each module maps to a production concern:

- `metadata.py`: schema understanding
- `planner.py`: intent-to-spec reasoning
- `generator.py`: code and config generation
- `validator.py`: self-checking and review findings
- `workflow.py`: agent orchestration

See `docs/INTERVIEW_EXPLANATION.md` for the full explanation.
