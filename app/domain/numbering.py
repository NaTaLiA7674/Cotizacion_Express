from sqlalchemy import text
from sqlalchemy.orm import Session


def next_number(db: Session, tenant_id: str, kind: str, year: int) -> int:
    row = db.execute(
        text(
            "INSERT INTO numbering_sequences (tenant_id, year, kind, next_value, updated_at) "
            "VALUES (:tenant_id, :year, :kind, 2, CURRENT_TIMESTAMP) "
            "ON CONFLICT(tenant_id, year, kind) DO UPDATE SET next_value = next_value + 1 "
            "RETURNING next_value"
        ),
        {"tenant_id": tenant_id, "year": year, "kind": kind},
    ).one()
    return int(row[0]) - 1
