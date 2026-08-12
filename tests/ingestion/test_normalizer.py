from datetime import date

from src.ingestion.normalizer import (
    normalize_column_name,
    normalize_location,
    normalize_status,
    parse_date,
)


def test_column_name_canonicalization() -> None:
    assert normalize_column_name("Shipment ID") == "shipment_id"
    assert normalize_column_name("shipment-id") == "shipment_id"
    assert normalize_column_name("pickup date") == "pickup_date"


def test_ambiguous_date_policy_is_deterministic() -> None:
    parsed, invalid = parse_date("01/02/2026")
    assert invalid is False
    assert parsed == date(2026, 1, 2)


def test_location_and_status_normalization() -> None:
    location, unknown_location = normalize_location(" Los Angeles, CA ")
    assert location == "Los Angeles"
    assert unknown_location is False

    status, unknown_status = normalize_status("completed")
    assert status == "delivered"
    assert unknown_status is False

