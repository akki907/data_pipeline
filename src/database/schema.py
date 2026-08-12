from __future__ import annotations

SHIPMENTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS shipments (
    shipment_id VARCHAR PRIMARY KEY,
    origin VARCHAR NOT NULL,
    destination VARCHAR NOT NULL,
    carrier VARCHAR,
    pickup_date DATE NOT NULL,
    expected_delivery_date DATE NOT NULL,
    actual_delivery_date DATE,
    status VARCHAR,
    shipping_cost DOUBLE,
    distance_km DOUBLE,
    delivery_delay_days INTEGER,
    is_late BOOLEAN,
    source_file VARCHAR,
    row_hash VARCHAR
)
"""

LOCATIONS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS locations (
    location_name VARCHAR PRIMARY KEY,
    location_type VARCHAR,
    canonical_name VARCHAR
)
"""

CARRIERS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS carriers (
    carrier_name VARCHAR PRIMARY KEY,
    canonical_name VARCHAR,
    service_level VARCHAR
)
"""

INGESTION_RUNS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id BIGINT,
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    rows_processed INTEGER,
    rows_accepted INTEGER,
    rows_rejected INTEGER,
    report_json VARCHAR
)
"""

