from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path
from typing import Any

import pandas as pd

from src.ingestion.normalizer import (
    normalize_carrier,
    is_missing,
    normalize_column_name,
    normalize_identifier,
    normalize_location,
    normalize_status,
    parse_date,
    parse_number,
    normalize_whitespace,
)


@dataclass
class CleaningResult:
    dataframe: pd.DataFrame
    invalid_dates: int
    invalid_numeric_values: int
    unknown_locations: int
    unknown_statuses: int
    missing_values_by_column: dict[str, int]
    rejected_rows: int
    duplicate_rows: int
    warnings: list[str]


@dataclass
class DimensionCleaningResult:
    dataframe: pd.DataFrame
    warnings: list[str]


def rename_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    renamed = dataframe.copy()
    renamed.columns = [normalize_column_name(column) for column in renamed.columns]
    return renamed


def _row_hash(values: dict[str, Any]) -> str:
    payload = "|".join("" if v is None else str(v) for v in values.values())
    return sha256(payload.encode("utf-8")).hexdigest()


def _clean_dataframe(dataframe: pd.DataFrame, source_file: Path) -> CleaningResult:
    renamed = rename_columns(dataframe)
    required_columns = [
        "shipment_id",
        "origin",
        "destination",
        "carrier",
        "pickup_date",
        "expected_delivery_date",
        "status",
        "shipping_cost",
        "distance_km",
    ]
    for column in required_columns:
        if column not in renamed.columns:
            renamed[column] = None
    if "actual_delivery_date" not in renamed.columns:
        renamed["actual_delivery_date"] = None

    cleaned_rows: list[dict[str, Any]] = []
    invalid_dates = 0
    invalid_numeric_values = 0
    unknown_locations = 0
    unknown_statuses = 0
    rejected_rows = 0
    duplicates = 0
    missing_values_by_column: dict[str, int] = {column: 0 for column in renamed.columns}
    seen_ids: set[str] = set()
    warnings: list[str] = []

    for _, row in renamed.iterrows():
        normalized: dict[str, Any] = {
            "shipment_id": normalize_identifier(row.get("shipment_id")),
            "origin": None,
            "destination": None,
            "carrier": normalize_carrier(row.get("carrier")),
            "pickup_date": None,
            "expected_delivery_date": None,
            "actual_delivery_date": None,
            "status": None,
            "shipping_cost": None,
            "distance_km": None,
            "source_file": source_file.name,
        }

        origin, origin_unknown = normalize_location(row.get("origin"))
        destination, destination_unknown = normalize_location(row.get("destination"))
        status, status_unknown = normalize_status(row.get("status"))
        pickup_date, pickup_invalid = parse_date(row.get("pickup_date"))
        expected_date, expected_invalid = parse_date(row.get("expected_delivery_date"))
        actual_date, actual_invalid = parse_date(row.get("actual_delivery_date"))
        shipping_cost, shipping_cost_invalid = parse_number(row.get("shipping_cost"))
        distance_km, distance_invalid = parse_number(row.get("distance_km"))

        normalized["origin"] = origin
        normalized["destination"] = destination
        normalized["status"] = status
        normalized["pickup_date"] = pickup_date
        normalized["expected_delivery_date"] = expected_date
        normalized["actual_delivery_date"] = actual_date
        normalized["shipping_cost"] = shipping_cost
        normalized["distance_km"] = distance_km
        normalized["row_hash"] = _row_hash(normalized)

        if origin_unknown:
            unknown_locations += 1
        if destination_unknown:
            unknown_locations += 1
        if status_unknown:
            unknown_statuses += 1
        invalid_dates += int(pickup_invalid) + int(expected_invalid) + int(actual_invalid)
        invalid_numeric_values += int(shipping_cost_invalid) + int(distance_invalid)

        for column in missing_values_by_column:
            if is_missing(row.get(column)):
                missing_values_by_column[column] += 1

        critical_missing = [
            normalized["shipment_id"] is None,
            normalized["origin"] is None,
            normalized["destination"] is None,
            normalized["pickup_date"] is None,
            normalized["expected_delivery_date"] is None,
        ]
        if any(critical_missing):
            rejected_rows += 1
            warnings.append(f"Rejected row from {source_file.name} due to missing critical fields.")
            continue

        shipment_id = normalized["shipment_id"]
        if shipment_id in seen_ids:
            duplicates += 1
            continue
        seen_ids.add(shipment_id)

        if normalized["actual_delivery_date"] and normalized["expected_delivery_date"]:
            delay_days = (normalized["actual_delivery_date"] - normalized["expected_delivery_date"]).days
            normalized["delivery_delay_days"] = max(delay_days, 0)
            normalized["is_late"] = delay_days > 0
        else:
            normalized["delivery_delay_days"] = None
            normalized["is_late"] = None

        cleaned_rows.append(normalized)

    cleaned = pd.DataFrame(cleaned_rows)
    if not cleaned.empty:
        cleaned["pickup_date"] = pd.to_datetime(cleaned["pickup_date"])
        cleaned["expected_delivery_date"] = pd.to_datetime(cleaned["expected_delivery_date"])
        cleaned["actual_delivery_date"] = pd.to_datetime(cleaned["actual_delivery_date"])

    return CleaningResult(
        dataframe=cleaned,
        invalid_dates=invalid_dates,
        invalid_numeric_values=invalid_numeric_values,
        unknown_locations=unknown_locations,
        unknown_statuses=unknown_statuses,
        missing_values_by_column=missing_values_by_column,
        rejected_rows=rejected_rows,
        duplicate_rows=duplicates,
        warnings=warnings,
    )


def clean_shipments(dataframe: pd.DataFrame, source_file: Path) -> CleaningResult:
    return _clean_dataframe(dataframe, source_file)


def clean_locations(dataframe: pd.DataFrame, source_file: Path) -> DimensionCleaningResult:
    renamed = rename_columns(dataframe)
    for column in ["location_name", "location_type", "canonical_name"]:
        if column not in renamed.columns:
            renamed[column] = None
    cleaned = renamed.copy()
    cleaned["location_name"] = cleaned["location_name"].map(lambda value: normalize_location(value)[0] or normalize_whitespace(value))
    cleaned["location_type"] = cleaned["location_type"].map(normalize_whitespace)
    cleaned["canonical_name"] = cleaned["canonical_name"].map(lambda value: normalize_location(value)[0] or normalize_whitespace(value))
    cleaned = cleaned.dropna(subset=["location_name"]).drop_duplicates(subset=["location_name"], keep="first")
    cleaned["source_file"] = source_file.name
    return DimensionCleaningResult(dataframe=cleaned, warnings=[])


def clean_carriers(dataframe: pd.DataFrame, source_file: Path) -> DimensionCleaningResult:
    renamed = rename_columns(dataframe)
    for column in ["carrier_name", "canonical_name", "service_level"]:
        if column not in renamed.columns:
            renamed[column] = None
    cleaned = renamed.copy()
    cleaned["carrier_name"] = cleaned["carrier_name"].map(normalize_carrier)
    cleaned["canonical_name"] = cleaned["canonical_name"].map(normalize_carrier)
    cleaned["service_level"] = cleaned["service_level"].map(normalize_whitespace)
    cleaned = cleaned.dropna(subset=["carrier_name"]).drop_duplicates(subset=["carrier_name"], keep="first")
    cleaned["source_file"] = source_file.name
    return DimensionCleaningResult(dataframe=cleaned, warnings=[])
