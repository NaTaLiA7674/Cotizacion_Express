import os
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _alembic(db_path: Path, *args: str) -> None:
    env = os.environ.copy()
    env.update(
        {
            "SECRET_KEY": "test-secret-key-0123456789",
            "CSRF_SECRET": "test-csrf-secret-0123456789",
            "PUBLIC_BASE_URL": "http://testserver",
            "DB_PATH": str(db_path),
        }
    )
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_migration_0006_adds_default_password_change_flag(tmp_path: Path) -> None:
    db_path = tmp_path / "initial_admin_password.db"
    _alembic(db_path, "upgrade", "0005")

    with sqlite3.connect(db_path) as connection:
        connection.execute("ALTER TABLE users DROP COLUMN must_change_password")
        before = {row[1] for row in connection.execute("PRAGMA table_info('users')")}
    assert "must_change_password" not in before

    _alembic(db_path, "upgrade", "head")

    with sqlite3.connect(db_path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info('users')")}
        default = connection.execute(
            "SELECT dflt_value FROM pragma_table_info('users') "
            "WHERE name = 'must_change_password'"
        ).fetchone()
    assert "must_change_password" in columns
    assert default == ("'0'",)
