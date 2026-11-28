import pytest
from pydantic import ValidationError

from app.settings import Settings


def test_ac021_settings_require_secrets(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("CSRF_SECRET", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
