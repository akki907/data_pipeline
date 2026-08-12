from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

import duckdb
import pandas as pd

from src.database.connection import get_connection
from src.database.schema import (
    CARRIERS_TABLE_SQL,
    INGESTION_RUNS_TABLE_SQL,
    LOCATIONS_TABLE_SQL,
    SHIPMENTS_TABLE_SQL,
)
from src.ingestion.validator import QualityReport


@dataclass
class SchemaColumn:
    table_name: str
    column_name: str
    data_type: str


class DuckDbRepository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.connection = get_connection(database_path)
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        self.connection.execute(SHIPMENTS_TABLE_SQL)
        self.connection.execute(LOCATIONS_TABLE_SQL)
        self.connection.execute(CARRIERS_TABLE_SQL)
        self.connection.execute(INGESTION_RUNS_TABLE_SQL)

    def replace_shipments(self, dataframe: pd.DataFrame) -> None:
        self.connection.execute("DELETE FROM shipments")
        if dataframe.empty:
            return
        self.connection.register("shipments_frame", dataframe)
        self.connection.execute(
            """
            INSERT INTO shipments
            SELECT
                shipment_id,
                origin,
                destination,
                carrier,
                CAST(pickup_date AS DATE),
                CAST(expected_delivery_date AS DATE),
                CAST(actual_delivery_date AS DATE),
                status,
                shipping_cost,
                distance_km,
                delivery_delay_days,
                is_late,
                source_file,
                row_hash
            FROM shipments_frame
            """
        )

    def replace_locations(self, dataframe: pd.DataFrame) -> None:
        self.connection.execute("DELETE FROM locations")
        if dataframe.empty:
            return
        self.connection.register("locations_frame", dataframe)
        self.connection.execute(
            """
            INSERT INTO locations
            SELECT
                location_name,
                location_type,
                canonical_name
            FROM locations_frame
            """
        )

    def replace_carriers(self, dataframe: pd.DataFrame) -> None:
        self.connection.execute("DELETE FROM carriers")
        if dataframe.empty:
            return
        self.connection.register("carriers_frame", dataframe)
        self.connection.execute(
            """
            INSERT INTO carriers
            SELECT
                carrier_name,
                canonical_name,
                service_level
            FROM carriers_frame
            """
        )

    def write_quality_report(self, report: QualityReport) -> None:
        payload = report.model_dump()
        self.connection.execute("DELETE FROM ingestion_runs")
        self.connection.execute(
            """
            INSERT INTO ingestion_runs VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                1,
                datetime.now(timezone.utc),
                datetime.now(timezone.utc),
                report.rows_processed,
                report.rows_accepted,
                report.rows_rejected,
                json.dumps(payload, default=str),
            ],
        )
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.database_path.with_name("quality_report.json").write_text(
            json.dumps(payload, indent=2, default=str),
            encoding="utf-8",
        )

    def read_quality_report(self) -> QualityReport:
        report_path = self.database_path.with_name("quality_report.json")
        if not report_path.exists():
            return QualityReport(
                rows_processed=0,
                rows_accepted=0,
                rows_rejected=0,
                duplicates=0,
                invalid_dates=0,
                invalid_numeric_values=0,
                unknown_locations=0,
                unknown_statuses=0,
            )
        return QualityReport.model_validate_json(report_path.read_text(encoding="utf-8"))

    def fetch_dataframe(self, sql: str) -> pd.DataFrame:
        return self.connection.execute(sql).fetchdf()

    def get_schema_rows(self) -> list[SchemaColumn]:
        rows = self.connection.execute(
            """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'main'
              AND table_name NOT IN ('ingestion_runs')
            ORDER BY table_name, ordinal_position
            """
        ).fetchall()
        return [SchemaColumn(*row) for row in rows]

    def get_table_names(self) -> list[str]:
        rows = self.connection.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'main'
              AND table_name NOT IN ('ingestion_runs')
            ORDER BY table_name
            """
        ).fetchall()
        return [row[0] for row in rows]

    def close(self) -> None:
        self.connection.close()
