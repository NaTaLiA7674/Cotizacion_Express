import os
from uuid import uuid4

import pytest

os.environ.setdefault("SECRET_KEY", "test-secret-key-0123456789")
os.environ.setdefault("CSRF_SECRET", "test-csrf-secret-0123456789")
os.environ.setdefault("DB_PATH", "var/test_cotizacion_express.db")
os.environ.setdefault("PUBLIC_BASE_URL", "http://testserver")

from app.infrastructure.db.base import metadata
from app.infrastructure.db.session import SessionLocal, engine


@pytest.fixture
def db_session():
    metadata.create_all(engine)
    with SessionLocal() as session:
        yield session
    metadata.drop_all(engine)


@pytest.fixture
def two_tenants():
    return str(uuid4()), str(uuid4())
