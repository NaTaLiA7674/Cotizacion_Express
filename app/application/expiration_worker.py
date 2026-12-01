from datetime import datetime, timedelta, timezone
import asyncio
import logging

from sqlalchemy import and_, select, update
from sqlalchemy.orm import Session

from app.application.expiration_service import expire_due_quotes
from app.infrastructure.db import models
from app.infrastructure.db.session import SessionLocal, utc_now

logger = logging.getLogger(__name__)
TASK_NAME = "quote-expiration"


def _acquire_lease(db: Session, owner: str, minutes: int = 5) -> bool:
    now = datetime.now(timezone.utc)
    lease_until = (now + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")
    row = db.execute(select(models.system_task_leases).where(models.system_task_leases.c.task_name == TASK_NAME)).mappings().first()
    if not row:
        db.execute(models.system_task_leases.insert().values(task_name=TASK_NAME, lease_until=lease_until, last_run_at=None, owner=owner, updated_at=utc_now()))
        db.commit()
        return True
    if row["lease_until"] and row["lease_until"] > utc_now() and row["owner"] != owner:
        return False
    result = db.execute(
        update(models.system_task_leases)
        .where(models.system_task_leases.c.task_name == TASK_NAME, and_(models.system_task_leases.c.lease_until == row["lease_until"]))
        .values(lease_until=lease_until, owner=owner, updated_at=utc_now())
    )
    db.commit()
    return result.rowcount > 0


def _release_lease(db: Session, owner: str) -> None:
    db.execute(
        update(models.system_task_leases)
        .where(models.system_task_leases.c.task_name == TASK_NAME, models.system_task_leases.c.owner == owner)
        .values(lease_until=None, last_run_at=utc_now(), owner=owner, updated_at=utc_now())
    )
    db.commit()


def run_expiration_once(owner: str = "worker") -> int:
    with SessionLocal() as db:
        if not _acquire_lease(db, owner):
            return 0
        try:
            return expire_due_quotes(db, correlation_id=f"expiration:{owner}")
        finally:
            try:
                _release_lease(db, owner)
            except Exception:
                logger.exception("No se pudo liberar lease de expiraci��n")


async def expiration_loop(stop_event: asyncio.Event, interval_seconds: int = 300) -> None:
    owner = f"lifespan-{id(stop_event)}"
    while not stop_event.is_set():
        try:
            await asyncio.to_thread(run_expiration_once, owner)
        except Exception:
            logger.exception("Error en worker de expiraci��n")
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
        except asyncio.TimeoutError:
            pass
