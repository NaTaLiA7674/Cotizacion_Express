import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
SETTINGS_ENV = {
    "SECRET_KEY": "test-secret-key-0123456789",
    "CSRF_SECRET": "test-csrf-secret-0123456789",
    "PUBLIC_BASE_URL": "http://testserver",
}


def _alembic(db_path: Path, *args: str) -> None:
    env = os.environ.copy()
    env.update(SETTINGS_ENV)
    env["DB_PATH"] = str(db_path)
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def _simulate_0002_schema(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        for table in ("quote_template", "system_task_leases", "notification_outbox", "telegram_user_links"):
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        for table, column in (
            ("telegram_pending_inputs", "payload_json"),
            ("telegram_pending_inputs", "step"),
            ("telegram_pending_inputs", "flow"),
            ("orders", "legacy_state"),
            ("quote_versions", "template_key"),
            ("tenant_settings", "pricing_rules_version"),
            ("tenant_settings", "pricing_rules_json"),
            ("catalog_items", "description"),
            ("customers", "customer_type"),
        ):
            conn.execute(f"ALTER TABLE {table} DROP COLUMN {column}")


def _seed_legacy_orders(db_path: Path) -> tuple[str, list[str]]:
    tenant_id = str(uuid4())
    user_id = str(uuid4())
    customer_id = str(uuid4())
    base_id = str(uuid4())
    quote_ids = [str(uuid4()), str(uuid4())]
    order_ids = [str(uuid4()), str(uuid4())]
    order_numbers = ["PED-2026-0001", "PED-2026-0002"]
    event_ids = [str(uuid4()), str(uuid4())]
    now = "2026-11-30T00:00:00Z"

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO tenants (id, razon_social, nit, email_contacto, activo, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 1, ?, ?)",
            (tenant_id, "Legacy SA", "900000001", "legacy@test.test", now, now),
        )
        conn.execute(
            "INSERT INTO users (id, tenant_id, email, password_hash, full_name, role, state, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 'SELLER', 'ACTIVE', ?, ?)",
            (user_id, tenant_id, "seller@test.test", "hash", "Vendedor", now, now),
        )
        conn.execute(
            "INSERT INTO customers (id, tenant_id, nombre, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (customer_id, tenant_id, "Cliente Legacy", now, now),
        )
        conn.execute(
            "INSERT INTO quote_bases (id, tenant_id, base_number, year, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (base_id, tenant_id, 1, "2026", now, now),
        )
        for index, quote_id in enumerate(quote_ids, start=1):
            conn.execute(
                "INSERT INTO quote_versions (id, tenant_id, base_id, version_number, status, customer_id, seller_id, "
                "global_discount_bp, conditions, notes, view_count, total_cents, version, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, 'ACEPTADA', ?, ?, 0, '', '', 0, 100000, 1, ?, ?)",
                (quote_id, tenant_id, base_id, index, customer_id, user_id, now, now),
            )
        for order_id, order_number, quote_id, state in zip(order_ids, order_numbers, quote_ids, ("CONFIRMADO", "FACTURADO")):
            conn.execute(
                "INSERT INTO orders (id, tenant_id, order_number, quote_version_id, state, version, total_cents, "
                "snapshot_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 1, 100000, '{}', ?, ?)",
                (order_id, tenant_id, order_number, quote_id, state, now, now),
            )
        conn.execute(
            "INSERT INTO order_events (id, tenant_id, order_id, to_state, actor_id, occurred_at, created_at) "
            "VALUES (?, ?, ?, 'CONFIRMADO', ?, ?, ?)",
            (event_ids[0], tenant_id, order_ids[0], user_id, now, now),
        )
        conn.execute(
            "INSERT INTO order_events (id, tenant_id, order_id, from_state, to_state, actor_id, occurred_at, created_at) "
            "VALUES (?, ?, ?, 'CONFIRMADO', 'FACTURADO', ?, ?, ?)",
            (event_ids[1], tenant_id, order_ids[1], user_id, now, now),
        )
    return tenant_id, order_ids


def _states(db_path: Path) -> list[tuple[str, str | None]]:
    with sqlite3.connect(db_path) as conn:
        return conn.execute("SELECT state, legacy_state FROM orders ORDER BY order_number").fetchall()


def test_migration_0003_is_idempotent_and_backfills_legacy_order_states(tmp_path: Path) -> None:
    db_path = tmp_path / "migration_0003.db"
    _alembic(db_path, "upgrade", "0002")
    _simulate_0002_schema(db_path)
    _seed_legacy_orders(db_path)

    _alembic(db_path, "upgrade", "head")
    assert _states(db_path) == [("EN_PROCESO", "CONFIRMADO"), ("COMPLETADO", "FACTURADO")]

    with sqlite3.connect(db_path) as conn:
        transitions = conn.execute(
            "SELECT from_state, to_state FROM order_events ORDER BY created_at, to_state"
        ).fetchall()
    assert ("EN_PROCESO",) in [(row[1],) for row in transitions]
    assert ("EN_PROCESO", "COMPLETADO") in transitions

    _alembic(db_path, "downgrade", "0002")
    _alembic(db_path, "upgrade", "head")
    assert _states(db_path) == [("EN_PROCESO", "CONFIRMADO"), ("COMPLETADO", "FACTURADO")]

    with sqlite3.connect(db_path) as conn:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        columns = {row[1] for row in conn.execute("PRAGMA table_info(telegram_pending_inputs)")}
        catalog_columns = {row[1] for row in conn.execute("PRAGMA table_info(catalog_items)")}
        customer_columns = {row[1] for row in conn.execute("PRAGMA table_info(customers)")}
        count = conn.execute("SELECT COUNT(*) FROM order_events").fetchone()[0]
    assert {"telegram_user_links", "notification_outbox", "system_task_leases", "quote_template"} <= tables
    assert {"flow", "step", "payload_json"} <= columns
    assert "description" in catalog_columns
    assert "customer_type" in customer_columns
    with sqlite3.connect(db_path) as conn:
        customer_type = conn.execute("SELECT customer_type FROM customers LIMIT 1").fetchone()[0]
    assert customer_type == "PERSONA"
    assert count == 2
