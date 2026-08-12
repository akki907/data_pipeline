from __future__ import annotations

from pydantic import BaseModel, Field


class QualityReport(BaseModel):
    rows_processed: int
    rows_accepted: int
    rows_rejected: int
    duplicates: int
    invalid_dates: int
    invalid_numeric_values: int
    unknown_locations: int
    unknown_statuses: int
    missing_values_by_column: dict[str, int] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


def build_quality_report(
    rows_processed: int,
    rows_accepted: int,
    cleaning_result: "CleaningResult",
) -> QualityReport:
    from src.ingestion.cleaner import CleaningResult

    if not isinstance(cleaning_result, CleaningResult):
        raise TypeError("cleaning_result must be a CleaningResult instance")
    return QualityReport(
        rows_processed=rows_processed,
        rows_accepted=rows_accepted,
        rows_rejected=cleaning_result.rejected_rows,
        duplicates=cleaning_result.duplicate_rows,
        invalid_dates=cleaning_result.invalid_dates,
        invalid_numeric_values=cleaning_result.invalid_numeric_values,
        unknown_locations=cleaning_result.unknown_locations,
        unknown_statuses=cleaning_result.unknown_statuses,
        missing_values_by_column=cleaning_result.missing_values_by_column,
        warnings=cleaning_result.warnings,
    )

