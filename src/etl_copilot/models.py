from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Column:
    name: str
    data_type: str
    description: str = ""
    semantic_tags: tuple[str, ...] = ()
    sample_values: tuple[Any, ...] = ()


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[Column, ...]
    description: str = ""
    freshness_column: str | None = None

    def column_names(self) -> set[str]:
        return {column.name for column in self.columns}

    def find_columns_by_tag(self, tag: str) -> list[Column]:
        return [column for column in self.columns if tag in column.semantic_tags]


@dataclass(frozen=True)
class SourceCatalog:
    warehouse: str
    tables: tuple[Table, ...]

    def table_map(self) -> dict[str, Table]:
        return {table.name: table for table in self.tables}


@dataclass(frozen=True)
class PipelineRequest:
    raw_text: str
    target_name: str | None = None
    schedule: str = "0 2 * * *"


@dataclass(frozen=True)
class TransformationStep:
    name: str
    description: str
    sql_hint: str


@dataclass(frozen=True)
class QualityCheck:
    name: str
    severity: str
    description: str
    sql: str


@dataclass(frozen=True)
class PipelineSpec:
    name: str
    intent_summary: str
    sources: tuple[str, ...]
    target_table: str
    grain: str
    schedule: str
    join_keys: dict[str, str]
    transformations: tuple[TransformationStep, ...]
    quality_checks: tuple[QualityCheck, ...]
    assumptions: tuple[str, ...] = ()
    open_questions: tuple[str, ...] = ()


@dataclass(frozen=True)
class GeneratedArtifact:
    path: str
    content: str


@dataclass(frozen=True)
class ValidationFinding:
    severity: str
    message: str
    recommendation: str


@dataclass
class CopilotRunResult:
    spec: PipelineSpec
    artifacts: list[GeneratedArtifact] = field(default_factory=list)
    findings: list[ValidationFinding] = field(default_factory=list)
