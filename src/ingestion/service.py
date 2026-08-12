from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json

import pandas as pd

from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.ingestion.cleaner import clean_carriers, clean_locations, clean_shipments
from src.ingestion.loader import discover_csv_files, load_csv_files
from src.ingestion.validator import QualityReport, build_quality_report


@dataclass
class IngestionOutcome:
    shipments: pd.DataFrame
    quality_report: QualityReport
    warnings: list[str]


class IngestionService:
    def __init__(self, config: AppConfig, repository: DuckDbRepository) -> None:
        self.config = config
        self.repository = repository

    def ingest(self, source_dir: Path | None = None) -> IngestionOutcome:
        root = source_dir or self.config.raw_data_dir
        self.config.ensure_directories()
        csv_files = discover_csv_files(root)
        if not csv_files:
            raise FileNotFoundError(f"No CSV files found in {root}")

        bundles = load_csv_files(csv_files)
        total_rows = 0
        shipments_frames: list[pd.DataFrame] = []
        locations_frames: list[pd.DataFrame] = []
        carriers_frames: list[pd.DataFrame] = []
        aggregate = {
            "invalid_dates": 0,
            "invalid_numeric_values": 0,
            "unknown_locations": 0,
            "unknown_statuses": 0,
            "rejected_rows": 0,
            "duplicate_rows": 0,
        }
        missing_values_by_column: dict[str, int] = {}
        warnings: list[str] = []

        for bundle in bundles:
            stem = bundle.path.stem.lower()
            if "location" in stem:
                result = clean_locations(bundle.dataframe, bundle.path)
                warnings.extend(result.warnings)
                if not result.dataframe.empty:
                    locations_frames.append(result.dataframe)
                continue
            if "carrier" in stem:
                result = clean_carriers(bundle.dataframe, bundle.path)
                warnings.extend(result.warnings)
                if not result.dataframe.empty:
                    carriers_frames.append(result.dataframe)
                continue

            total_rows += len(bundle.dataframe)
            result = clean_shipments(bundle.dataframe, bundle.path)
            warnings.extend(result.warnings)
            for key in aggregate:
                aggregate[key] += getattr(result, key)
            for column, count in result.missing_values_by_column.items():
                missing_values_by_column[column] = missing_values_by_column.get(column, 0) + count
            if not result.dataframe.empty:
                shipments_frames.append(result.dataframe)

        shipments = pd.concat(shipments_frames, ignore_index=True) if shipments_frames else pd.DataFrame()
        if not shipments.empty:
            duplicate_count = int(shipments.duplicated(subset=["shipment_id"]).sum())
            if duplicate_count:
                aggregate["duplicate_rows"] += duplicate_count
                shipments = shipments.drop_duplicates(subset=["shipment_id"], keep="first").reset_index(drop=True)
        if not shipments.empty:
            shipments["pickup_date"] = pd.to_datetime(shipments["pickup_date"])
            shipments["expected_delivery_date"] = pd.to_datetime(shipments["expected_delivery_date"])
            shipments["actual_delivery_date"] = pd.to_datetime(shipments["actual_delivery_date"])
        locations = pd.concat(locations_frames, ignore_index=True) if locations_frames else pd.DataFrame()
        carriers = pd.concat(carriers_frames, ignore_index=True) if carriers_frames else pd.DataFrame()
        self.repository.replace_shipments(shipments)
        self.repository.replace_locations(locations)
        self.repository.replace_carriers(carriers)
        self.repository.write_quality_report(
            QualityReport(
                rows_processed=total_rows,
                rows_accepted=len(shipments),
                rows_rejected=aggregate["rejected_rows"],
                duplicates=aggregate["duplicate_rows"],
                invalid_dates=aggregate["invalid_dates"],
                invalid_numeric_values=aggregate["invalid_numeric_values"],
                unknown_locations=aggregate["unknown_locations"],
                unknown_statuses=aggregate["unknown_statuses"],
                missing_values_by_column=missing_values_by_column,
                warnings=warnings,
            )
        )
        return IngestionOutcome(
            shipments=shipments,
            quality_report=self.repository.read_quality_report(),
            warnings=warnings,
        )
