from __future__ import annotations

from dataclasses import dataclass

from src.database.repository import DuckDbRepository


@dataclass
class SchemaSummary:
    text: str
    table_names: list[str]


class SchemaProvider:
    def __init__(self, repository: DuckDbRepository) -> None:
        self.repository = repository

    def build_summary(self) -> SchemaSummary:
        rows = self.repository.get_schema_rows()
        table_names = self.repository.get_table_names()
        grouped: dict[str, list[str]] = {}
        for row in rows:
            grouped.setdefault(row.table_name, []).append(f"{row.column_name} ({row.data_type})")
        blocks = []
        for table_name in table_names:
            columns = ", ".join(grouped.get(table_name, []))
            blocks.append(f"{table_name}: {columns}")
        return SchemaSummary(text="\n".join(blocks), table_names=table_names)

