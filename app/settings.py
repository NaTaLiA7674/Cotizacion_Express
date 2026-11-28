from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    db_path: str = "var/cotizacion_express.db"
    session_ttl_hours: int = Field(default=8, ge=1, le=24)
    public_base_url: str = "http://127.0.0.1:8000"
    secret_key: str = Field(min_length=16)
    csrf_secret: str = Field(min_length=16)
    argon2_time_cost: int = Field(default=2, ge=1, le=10)
    argon2_memory_cost: int = Field(default=65536, ge=8192)
    argon2_parallelism: int = Field(default=2, ge=1, le=8)
    log_level: str = "INFO"
    telegram_enabled: bool = False
    telegram_mode: Literal["polling", "webhook"] = "polling"
    telegram_bot_token: SecretStr | None = None
    telegram_bot_username: str | None = None
    telegram_webhook_secret: SecretStr | None = None

    @model_validator(mode="after")
    def validate_telegram(self) -> "Settings":
        if self.telegram_enabled and not self.telegram_bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN es obligatorio cuando Telegram está habilitado")
        if self.telegram_enabled and self.telegram_mode == "webhook" and not self.telegram_webhook_secret:
            raise ValueError("TELEGRAM_WEBHOOK_SECRET es obligatorio en modo webhook")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
