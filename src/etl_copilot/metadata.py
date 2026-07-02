from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from etl_copilot.models import Column, SourceCatalog, Table


def load_catalog(path: str | Path) -> SourceCatalog:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    tables: list[Table] = []

    for table_raw in raw["tables"]:
        columns = tuple(
            Column(
                name=column["name"],
                data_type=column["data_type"],
                description=column.get("description", ""),
                semantic_tags=tuple(column.get("semantic_tags") or infer_semantic_tags(column)),
                sample_values=tuple(column.get("sample_values", ())),
            )
            for column in table_raw["columns"]
        )
        tables.append(
            Table(
                name=table_raw["name"],
                description=table_raw.get("description", ""),
                columns=columns,
                freshness_column=table_raw.get("freshness_column"),
            )
        )

    return SourceCatalog(warehouse=raw.get("warehouse", "unknown"), tables=tuple(tables))


def infer_semantic_tags(column: dict[str, Any]) -> list[str]:
    name = column["name"].lower()
    data_type = column["data_type"].lower()
    tags: list[str] = []

    if name.endswith("_id") or name == "id":
        tags.append("identifier")
    if "email" in name:
        tags.append("email")
    if "amount" in name or "price" in name or "revenue" in name:
        tags.append("money")
    if "currency" in name:
        tags.append("currency")
    if "status" in name or "state" in name:
        tags.append("status")
    if "created" in name or "updated" in name or "timestamp" in name or "date" in name:
        tags.append("time")
    if data_type in {"timestamp", "date", "datetime"} and "time" not in tags:
        tags.append("time")

    return tags


def summarize_catalog(catalog: SourceCatalog) -> str:
    lines = [f"Warehouse: {catalog.warehouse}", "Tables:"]
    for table in catalog.tables:
        lines.append(f"- {table.name}: {table.description}")
        for column in table.columns:
            tags = f" [{', '.join(column.semantic_tags)}]" if column.semantic_tags else ""
            lines.append(f"  - {column.name}: {column.data_type}{tags}")
    return "\n".join(lines)
