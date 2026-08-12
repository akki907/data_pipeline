import duckdb
import pytest

from src.text_to_sql.sql_validator import SqlValidationError, SqlValidator


def test_sql_validator_allows_simple_select() -> None:
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE shipments(shipment_id VARCHAR, status VARCHAR)")
    validator = SqlValidator()
    sql = validator.validate("SELECT shipment_id FROM shipments", conn)
    assert sql == "SELECT shipment_id FROM shipments"


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM shipments",
        "SELECT * FROM missing_table",
        "SELECT bad_column FROM shipments",
        "SELECT * FROM shipments; SELECT 1",
        "SELECT * FROM read_csv('file.csv')",
    ],
)
def test_sql_validator_rejects_unsafe_or_invalid_sql(sql: str) -> None:
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE shipments(shipment_id VARCHAR, status VARCHAR)")
    validator = SqlValidator()
    with pytest.raises(SqlValidationError):
        validator.validate(sql, conn)

