from __future__ import annotations

from etl_copilot.models import PipelineSpec, SourceCatalog, ValidationFinding


def validate_spec(spec: PipelineSpec, catalog: SourceCatalog) -> list[ValidationFinding]:
    findings: list[ValidationFinding] = []
    table_map = catalog.table_map()

    for source in spec.sources:
        if source not in table_map:
            findings.append(
                ValidationFinding(
                    severity="error",
                    message=f"Source `{source}` does not exist in the metadata catalog.",
                    recommendation="Refresh metadata or choose a valid source table.",
                )
            )
            continue

        table = table_map[source]
        join_key = spec.join_keys.get(source)
        if join_key and join_key not in table.column_names():
            findings.append(
                ValidationFinding(
                    severity="error",
                    message=f"Join key `{join_key}` is missing from `{source}`.",
                    recommendation="Inspect source columns and choose a valid key before deployment.",
                )
            )

        money_columns = table.find_columns_by_tag("money")
        for column in money_columns:
            if "cent" in column.description.lower() or any(isinstance(value, int) and value > 1000 for value in column.sample_values):
                findings.append(
                    ValidationFinding(
                        severity="warning",
                        message=f"`{source}.{column.name}` appears to be stored in minor currency units.",
                        recommendation="Normalize amount by dividing by 100 and document the currency unit assumption.",
                    )
                )

        if table.find_columns_by_tag("currency"):
            findings.append(
                ValidationFinding(
                    severity="info",
                    message=f"`{source}` contains currency fields.",
                    recommendation="Decide whether reporting should preserve source currency or convert to a canonical currency.",
                )
            )

    if not spec.open_questions:
        findings.append(
            ValidationFinding(
                severity="info",
                message="No blocking clarification questions were inferred.",
                recommendation="Proceed with code review and sample execution.",
            )
        )

    return findings


def format_findings(findings: list[ValidationFinding]) -> str:
    if not findings:
        return "No validation findings."
    return "\n".join(
        f"- [{finding.severity.upper()}] {finding.message} Recommendation: {finding.recommendation}"
        for finding in findings
    )
