from __future__ import annotations

from pathlib import Path
import random
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import AppConfig


def _dirty_location(name: str, rng: random.Random) -> str:
    variants = {
        "New York": [" New York ", "new york", "NYC", "New York City", "new york, ny"],
        "Los Angeles": ["Los Angeles", "LA", "Los Angeles, CA", " los angeles "],
        "Chicago": ["Chicago", " chicago ", "CHICAGO"],
        "Dallas": ["Dallas", "dallas ", "DALLAS"],
        "Seattle": ["Seattle", " seattle ", "SEATTLE"],
    }
    options = variants.get(name, [name])
    return rng.choice(options)


def _dirty_status(status: str, rng: random.Random) -> str:
    variants = {
        "delivered": ["Delivered", "delivered", "DELIVERED", "complete", "completed"],
        "in_transit": ["in transit", "IN_TRANSIT", "shipped"],
        "delayed": ["Delayed", "late", "DELAYED"],
        "pending": ["pending", "Pending"],
        "cancelled": ["cancelled", "canceled", "CANCELLED"],
    }
    return rng.choice(variants.get(status, [status]))


def generate_dataset(output_dir: Path, seed: int = 42, rows: int = 1000) -> None:
    rng = random.Random(seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    carriers = [
        {"carrier_name": "FedEx", "canonical_name": "FedEx", "service_level": "express"},
        {"carrier_name": "UPS", "canonical_name": "UPS", "service_level": "ground"},
        {"carrier_name": "DHL", "canonical_name": "DHL", "service_level": "international"},
        {"carrier_name": "Maersk", "canonical_name": "Maersk", "service_level": "ocean"},
    ]
    pd.DataFrame(carriers).to_csv(output_dir / "carriers.csv", index=False)

    locations = [
        {"location_name": "New York", "location_type": "city", "canonical_name": "New York"},
        {"location_name": "Los Angeles", "location_type": "city", "canonical_name": "Los Angeles"},
        {"location_name": "Chicago", "location_type": "city", "canonical_name": "Chicago"},
        {"location_name": "Dallas", "location_type": "city", "canonical_name": "Dallas"},
        {"location_name": "Seattle", "location_type": "city", "canonical_name": "Seattle"},
    ]
    pd.DataFrame(locations).to_csv(output_dir / "locations.csv", index=False)

    rows_out = []
    base_pickup = pd.Timestamp("2026-01-01")
    carrier_names = ["FedEx", "UPS", "DHL", "Maersk"]
    origins = ["New York", "Chicago", "Dallas", "Seattle"]
    destinations = ["Los Angeles", "New York", "Chicago", "Dallas", "Seattle"]
    statuses = ["delivered", "in_transit", "delayed", "pending", "cancelled"]
    for idx in range(rows):
        shipment_id = f"S{idx + 1:05d}"
        origin = _dirty_location(rng.choice(origins), rng)
        destination = _dirty_location(rng.choice(destinations), rng)
        carrier = rng.choice(carrier_names)
        pickup = base_pickup + pd.Timedelta(days=rng.randint(0, 89))
        expected = pickup + pd.Timedelta(days=rng.randint(1, 7))
        late = rng.random() < 0.28
        actual = expected + pd.Timedelta(days=rng.randint(1, 6)) if late else expected + pd.Timedelta(days=rng.randint(-1, 1))
        status = rng.choice(statuses)
        if status == "delivered" and late:
            status = "delayed"
        shipping_cost = round(rng.uniform(25, 750), 2)
        distance_km = round(rng.uniform(120, 3200), 1)
        row = {
            "Shipment ID": shipment_id if idx % 2 else shipment_id.lower(),
            "origin": origin,
            "destination": destination,
            "carrier": carrier if idx % 4 else carrier.upper(),
            "pickup_date": pickup.strftime(rng.choice(["%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d", "%b %d, %Y"])),
            "expected_delivery_date": expected.strftime(rng.choice(["%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y"])),
            "actual_delivery_date": actual.strftime(rng.choice(["%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"])) if status != "in_transit" else "",
            "status": _dirty_status(status, rng),
            "shipping_cost": f"${shipping_cost}" if idx % 5 == 0 else shipping_cost,
            "distance_km": f"{distance_km:,}" if idx % 7 == 0 else distance_km,
        }
        if idx % 37 == 0:
            row["destination"] = " Los Angeles, CA "
        if idx % 41 == 0:
            row["origin"] = " NYC "
        if idx % 53 == 0:
            row["shipping_cost"] = "invalid"
        if idx % 67 == 0:
            row["actual_delivery_date"] = "01/02/2026"
        rows_out.append(row)

    duplicate_slice = rows_out[:25]
    rows_out.extend(duplicate_slice)
    pd.DataFrame(rows_out).to_csv(output_dir / "shipments.csv", index=False)


def main() -> None:
    config = AppConfig.from_env()
    generate_dataset(config.raw_data_dir)
    generate_dataset(config.sample_data_dir)
    print(f"Generated sample data in {config.raw_data_dir} and {config.sample_data_dir}")


if __name__ == "__main__":
    main()

