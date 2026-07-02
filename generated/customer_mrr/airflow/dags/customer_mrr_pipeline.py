from __future__ import annotations

from airflow import DAG
from airflow.operators.bash import BashOperator
from pendulum import datetime


with DAG(
    dag_id="customer_mrr_pipeline",
    start_date=datetime(2026, 1, 1, tz="UTC"),
    schedule="0 2 * * *",
    catchup=False,
    default_args={"retries": 2},
    tags=["agentic-etl", "dbt"],
) as dag:
    dbt_deps = BashOperator(
        task_id="dbt_deps",
        bash_command="dbt deps",
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command="dbt build --select mart_customer_mrr+",
    )

    quality_checks = BashOperator(
        task_id="quality_checks",
        bash_command="dbt test --select mart_customer_mrr",
    )

    dbt_deps >> dbt_build >> quality_checks
