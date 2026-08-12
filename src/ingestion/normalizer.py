from __future__ import annotations

from datetime import date, datetime
import re
from typing import Any


MISSING_VALUES = {"", "null", "none", "nan", "na", "n/a", "nil", "undefined"}

COLUMN_ALIASES = {
    "shipment id": "shipment_id",
    "shipment-id": "shipment_id",
    "shipment_id": "shipment_id",
    "shipmentid": "shipment_id",
    "origin": "origin",
    "from": "origin",
    "destination": "destination",
    "to": "destination",
    "carrier": "carrier",
    "carrier name": "carrier",
    "pickup date": "pickup_date",
    "pickup-date": "pickup_date",
    "expected delivery date": "expected_delivery_date",
    "expected-delivery-date": "expected_delivery_date",
    "actual delivery date": "actual_delivery_date",
    "actual-delivery-date": "actual_delivery_date",
    "status": "status",
    "shipping cost": "shipping_cost",
    "shipping-cost": "shipping_cost",
    "distance km": "distance_km",
    "distance-km": "distance_km",
    "distance": "distance_km",
}

LOCATION_MAP = {
    "nyc": "New York",
    "new york": "New York",
    "new york city": "New York",
    "new york, ny": "New York",
    "la": "Los Angeles",
    "los angeles": "Los Angeles",
    "los angeles ca": "Los Angeles",
    "los angeles, ca": "Los Angeles",
    "chicago": "Chicago",
    "dallas": "Dallas",
    "seattle": "Seattle",
}

STATUS_MAP = {
    "delivered": "delivered",
    "complete": "delivered",
    "completed": "delivered",
    "in transit": "in_transit",
    "in_transit": "in_transit",
    "shipped": "in_transit",
    "late": "delayed",
    "delayed": "delayed",
    "pending": "pending",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "returned": "returned",
}

CARRIER_MAP = {
    "fedex": "FedEx",
    "ups": "UPS",
    "dhl": "DHL",
    "maersk": "Maersk",
}

READABLE_DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%b %d, %Y",
    "%m/%d/%Y",
    "%d-%m-%Y",
]


def is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and value != value:
        return True
    text = str(value).strip().lower()
    return text in MISSING_VALUES


def normalize_whitespace(value: Any) -> str | None:
    if is_missing(value):
        return None
    return re.sub(r"\s+", " ", str(value).strip())


def normalize_column_name(name: str) -> str:
    normalized = re.sub(r"[\s\-]+", " ", str(name).strip().lower())
    normalized = re.sub(r"[^a-z0-9_ ]+", "", normalized)
    normalized = normalized.replace(" ", "_")
    return COLUMN_ALIASES.get(normalized.replace("_", " "), COLUMN_ALIASES.get(normalized, normalized))


def normalize_location(value: Any) -> tuple[str | None, bool]:
    text = normalize_whitespace(value)
    if text is None:
        return None, False
    key = re.sub(r"[^a-z0-9 ]+", "", text.lower())
    key = re.sub(r"\s+", " ", key).strip()
    canonical = LOCATION_MAP.get(key)
    if canonical:
        return canonical, False
    return text.title(), True


def normalize_status(value: Any) -> tuple[str | None, bool]:
    text = normalize_whitespace(value)
    if text is None:
        return None, False
    key = re.sub(r"[^a-z0-9_ ]+", "", text.lower())
    key = re.sub(r"\s+", " ", key).strip()
    canonical = STATUS_MAP.get(key)
    if canonical:
        return canonical, False
    return "unknown", True


def normalize_carrier(value: Any) -> str | None:
    text = normalize_whitespace(value)
    if text is None:
        return None
    key = re.sub(r"[^a-z0-9 ]+", "", text.lower())
    key = re.sub(r"\s+", " ", key).strip()
    return CARRIER_MAP.get(key, text.title())


def parse_date(value: Any) -> tuple[date | None, bool]:
    if is_missing(value):
        return None, False
    text = normalize_whitespace(value)
    if text is None:
        return None, False
    for fmt in READABLE_DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date(), False
        except ValueError:
            continue
    return None, True


def parse_number(value: Any) -> tuple[float | None, bool]:
    if is_missing(value):
        return None, False
    text = normalize_whitespace(value)
    if text is None:
        return None, False
    cleaned = re.sub(r"[$,]", "", text)
    try:
        return float(cleaned), False
    except ValueError:
        return None, True


def normalize_identifier(value: Any) -> str | None:
    text = normalize_whitespace(value)
    if text is None:
        return None
    return text.upper()
