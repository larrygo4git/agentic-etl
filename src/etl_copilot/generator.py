from __future__ import annotations

from pathlib import Path

from etl_copilot.models import GeneratedArtifact, PipelineSpec, SourceCatalog


def generate_artifacts(spec: PipelineSpec, catalog: SourceCatalog) -> list[GeneratedArtifact]:
    artifacts: list[GeneratedArtifact] = []
    table_map = catalog.table_map()

    for source in spec.sources:
        table = table_map[source]
        model_name = source.replace(".", "_")
        artifacts.append(
            GeneratedArtifact(
                path=f"dbt/models/staging/stg_{model_name}.sql",
                content=generate_staging_model(source, table.column_names()),
            )
        )

    artifacts.extend(
        [
            GeneratedArtifact(
                path="dbt/models/staging/sources.yml",
                content=generate_sources_yml(spec, catalog),
            ),
            GeneratedArtifact(
                path=f"dbt/models/marts/{spec.target_table}.sql",
                content=generate_mart_model(spec),
            ),
            GeneratedArtifact(
                path="dbt/models/marts/schema.yml",
                content=generate_schema_yml(spec),
            ),
            GeneratedArtifact(
                path=f"airflow/dags/{spec.name}.py",
                content=generate_airflow_dag(spec),
            ),
            GeneratedArtifact(
                path="quality/custom_checks.sql",
                content=generate_quality_sql(spec),
            ),
            GeneratedArtifact(
                path="PIPELINE_PLAN.md",
                content=generate_pipeline_plan(spec),
            ),
        ]
    )
    return artifacts


def generate_staging_model(source: str, column_names: set[str]) -> str:
    selected_columns = sorted(column_names)
    select_clause = ",\n    ".join(selected_columns)
    freshness = next((name for name in selected_columns if name in {"updated_at", "created_at"}), None)
    freshness_line = f"\nwhere {freshness} is not null" if freshness else ""
    return f"""{{{{ config(materialized='view') }}}}

select
    {select_clause}
from {{{{ source('{source.split('.')[0]}', '{source.split('.')[-1]}') }}}}{freshness_line}
"""


def generate_sources_yml(spec: PipelineSpec, catalog: SourceCatalog) -> str:
    table_map = catalog.table_map()
    grouped: dict[str, list[str]] = {}
    for source in spec.sources:
        database, table = source.split(".", 1) if "." in source else ("raw", source)
        grouped.setdefault(database, []).append(table)

    source_blocks = ["version: 2", "", "sources:"]
    for database, tables in grouped.items():
        source_blocks.append(f"  - name: {database}")
        source_blocks.append(f"    description: Raw {database} source tables used by generated ETL assets.")
        source_blocks.append("    tables:")
        for table_name in tables:
            full_name = f"{database}.{table_name}"
            description = table_map[full_name].description if full_name in table_map else ""
            source_blocks.append(f"      - name: {table_name}")
            if description:
                source_blocks.append(f"        description: {description}")
    return "\n".join(source_blocks) + "\n"


def generate_mart_model(spec: PipelineSpec) -> str:
    customer_source = next((source for source in spec.sources if "customer" in source or "account" in source), "")
    payment_source = next((source for source in spec.sources if "payment" in source or "charge" in source), "")
    customer_model = f"stg_{customer_source.replace('.', '_')}" if customer_source else "stg_customers"
    payment_model = f"stg_{payment_source.replace('.', '_')}" if payment_source else "stg_payments"

    return f"""{{{{ config(materialized='incremental', unique_key=['customer_id', 'revenue_month']) }}}}

with customers as (
    select
        customer_id,
        email,
        created_at as customer_created_at
    from {{{{ ref('{customer_model}') }}}}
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
    from {{{{ ref('{payment_model}') }}}}
    where status = 'succeeded'
    {{% if is_incremental() %}}
      and paid_at >= (select coalesce(max(revenue_month), '1900-01-01') from {{{{ this }}}})
    {{% endif %}}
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
"""


def generate_schema_yml(spec: PipelineSpec) -> str:
    return f"""version: 2

models:
  - name: {spec.target_table}
    description: Customer monthly recurring revenue mart generated by Agentic ETL Copilot.
    columns:
      - name: customer_id
        tests:
          - not_null
      - name: revenue_month
        tests:
          - not_null
      - name: mrr_amount
        tests:
          - not_null
    tests:
      - dbt_utils.unique_combination_of_columns:
          combination_of_columns:
            - customer_id
            - revenue_month
"""


def generate_airflow_dag(spec: PipelineSpec) -> str:
    return f'''from __future__ import annotations

from airflow import DAG
from airflow.operators.bash import BashOperator
from pendulum import datetime


with DAG(
    dag_id="{spec.name}",
    start_date=datetime(2026, 1, 1, tz="UTC"),
    schedule="{spec.schedule}",
    catchup=False,
    default_args={{"retries": 2}},
    tags=["agentic-etl", "dbt"],
) as dag:
    dbt_deps = BashOperator(
        task_id="dbt_deps",
        bash_command="dbt deps",
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command="dbt build --select {spec.target_table}+",
    )

    quality_checks = BashOperator(
        task_id="quality_checks",
        bash_command="dbt test --select {spec.target_table}",
    )

    dbt_deps >> dbt_build >> quality_checks
'''


def generate_quality_sql(spec: PipelineSpec) -> str:
    blocks = []
    for check in spec.quality_checks:
        blocks.append(f"-- {check.name} [{check.severity}]\n-- {check.description}\n{check.sql};")
    return "\n\n".join(blocks) + "\n"


def generate_pipeline_plan(spec: PipelineSpec) -> str:
    transformations = "\n".join(
        f"- {step.name}: {step.description}\n  SQL hint: `{step.sql_hint}`"
        for step in spec.transformations
    )
    checks = "\n".join(f"- {check.name} ({check.severity}): {check.description}" for check in spec.quality_checks)
    assumptions = "\n".join(f"- {assumption}" for assumption in spec.assumptions)
    questions = "\n".join(f"- {question}" for question in spec.open_questions) or "- None"

    return f"""# Generated Pipeline Plan

## Intent
{spec.intent_summary}

## Target
- Pipeline: `{spec.name}`
- Target table: `{spec.target_table}`
- Grain: {spec.grain}
- Schedule: `{spec.schedule}`

## Sources
{chr(10).join(f"- `{source}`" for source in spec.sources)}

## Join Keys
{chr(10).join(f"- `{source}` -> `{key}`" for source, key in spec.join_keys.items())}

## Transformations
{transformations}

## Quality Checks
{checks}

## Assumptions
{assumptions}

## Open Questions
{questions}
"""


def write_artifacts(artifacts: list[GeneratedArtifact], output_dir: str | Path) -> None:
    output_path = Path(output_dir)
    for artifact in artifacts:
        target = output_path / artifact.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(artifact.content, encoding="utf-8")
