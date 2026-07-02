from __future__ import annotations

from etl_copilot.models import PipelineRequest, PipelineSpec, QualityCheck, SourceCatalog, TransformationStep


def plan_pipeline(request: PipelineRequest, catalog: SourceCatalog) -> PipelineSpec:
    text = request.raw_text.lower()
    target_table = request.target_name or infer_target_table(text)
    sources = infer_sources(text, catalog)
    join_keys = infer_join_keys(sources, catalog)

    transformations = (
        TransformationStep(
            name="stage_customers",
            description="Normalize customer/account fields into a stable staging model.",
            sql_hint="select customer/account identifiers, email, lifecycle status, and timestamps",
        ),
        TransformationStep(
            name="stage_payments",
            description="Keep succeeded payments and normalize amount and currency fields.",
            sql_hint="filter payment status to succeeded and convert cents to major currency units when needed",
        ),
        TransformationStep(
            name="build_customer_mrr",
            description="Aggregate successful payments to customer-month grain.",
            sql_hint="date_trunc payment timestamp to month, group by customer, and sum normalized amount",
        ),
    )

    quality_checks = (
        QualityCheck(
            name="customer_key_not_null",
            severity="error",
            description="Every mart row must have a customer identifier.",
            sql=f"select * from {target_table} where customer_id is null",
        ),
        QualityCheck(
            name="mrr_non_negative",
            severity="error",
            description="MRR should not be negative after successful payment filtering.",
            sql=f"select * from {target_table} where mrr_amount < 0",
        ),
        QualityCheck(
            name="one_row_per_customer_month",
            severity="error",
            description="The mart grain is one row per customer per month.",
            sql=(
                f"select customer_id, revenue_month, count(*) from {target_table} "
                "group by 1, 2 having count(*) > 1"
            ),
        ),
    )

    assumptions = (
        "Payment amounts are stored in minor units when the source column description mentions cents.",
        "Only succeeded payments are included in revenue metrics.",
        "The first MVP generates dbt SQL and an Airflow DAG rather than deploying them automatically.",
    )
    open_questions = tuple(question for question in infer_open_questions(sources, catalog) if question)

    return PipelineSpec(
        name="customer_mrr_pipeline",
        intent_summary=request.raw_text.strip(),
        sources=tuple(sources),
        target_table=target_table,
        grain="one row per customer per revenue month",
        schedule=request.schedule,
        join_keys=join_keys,
        transformations=transformations,
        quality_checks=quality_checks,
        assumptions=assumptions,
        open_questions=open_questions,
    )


def infer_target_table(text: str) -> str:
    if "mrr" in text or "recurring revenue" in text:
        return "mart_customer_mrr"
    if "customer" in text:
        return "mart_customer_metrics"
    return "mart_generated_pipeline"


def infer_sources(text: str, catalog: SourceCatalog) -> list[str]:
    selected: list[str] = []
    for table in catalog.tables:
        table_key = table.name.lower()
        if any(part in text for part in table_key.replace(".", "_").split("_")):
            selected.append(table.name)

    if "mrr" in text or "revenue" in text or "payment" in text:
        selected.extend(
            table.name
            for table in catalog.tables
            if any(token in table.name.lower() for token in ("payment", "charge", "invoice"))
        )
    if "customer" in text or "account" in text:
        selected.extend(
            table.name
            for table in catalog.tables
            if any(token in table.name.lower() for token in ("customer", "account"))
        )

    return sorted(set(selected)) or [catalog.tables[0].name]


def infer_join_keys(sources: list[str], catalog: SourceCatalog) -> dict[str, str]:
    table_map = catalog.table_map()
    keys: dict[str, str] = {}
    for source in sources:
        table = table_map[source]
        names = table.column_names()
        if "customer_id" in names:
            keys[source] = "customer_id"
        elif "account_id" in names:
            keys[source] = "account_id"
        elif "id" in names:
            keys[source] = "id"
    return keys


def infer_open_questions(sources: list[str], catalog: SourceCatalog) -> list[str]:
    table_map = catalog.table_map()
    questions: list[str] = []

    has_currency = any(table_map[source].find_columns_by_tag("currency") for source in sources)
    if has_currency:
        questions.append("Should the mart convert all currencies to one reporting currency?")

    has_email_join = any("email" in table_map[source].column_names() for source in sources)
    if has_email_join:
        questions.append("Is email allowed as a fallback join key when customer_id is missing?")

    return questions
