# Data Quality Policy

- missing or malformed critical identifiers and dates are rejected
- unknown locations and statuses are flagged deterministically
- invalid numeric values are converted to nulls
- duplicate shipment IDs are dropped on ingest
- ingestion produces a structured quality report for every run

