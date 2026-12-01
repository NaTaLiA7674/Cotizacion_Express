from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AuditEvent:
    tenant_id: str | None
    actor_id: str | None
    actor_type: str
    action: str
    entity_type: str
    entity_id: str
    before_json: str | None
    after_json: str | None
    correlation_id: str
    occurred_at: str


class AuditPort(ABC):
    @abstractmethod
    def record(self, event: AuditEvent) -> None:
        raise NotImplementedError


class ClockPort(ABC):
    @abstractmethod
    def now(self) -> datetime:
        raise NotImplementedError


class PdfPort(ABC):
    @abstractmethod
    def render(self, snapshot: dict, settings: dict) -> bytes:
        raise NotImplementedError


class TokenGeneratorPort(ABC):
    @abstractmethod
    def opaque(self, nbytes: int = 32) -> str:
        raise NotImplementedError

    @abstractmethod
    def uuid4(self) -> str:
        raise NotImplementedError


class RateLimitPort(ABC):
    @abstractmethod
    def check(self, scope: str, key: str, limit: int, window_seconds: int) -> None:
        raise NotImplementedError


class TelegramPort(ABC):
    @abstractmethod
    def send_document(self, chat_id: str, filename: str, content: bytes, caption: str = "") -> dict:
        raise NotImplementedError

    @abstractmethod
    def send_message(self, chat_id: str, text: str, reply_markup: dict | None = None) -> dict:
        raise NotImplementedError

    @abstractmethod
    def answer_callback(self, callback_query_id: str, text: str = "") -> dict:
        raise NotImplementedError

    @abstractmethod
    def get_updates(self, offset: int | None = None, timeout: int = 10) -> list[dict]:
        raise NotImplementedError

    @abstractmethod
    def set_my_commands(self, commands: list[dict]) -> dict:
        raise NotImplementedError

    @abstractmethod
    def set_chat_menu_button(self, button: dict) -> dict:
        raise NotImplementedError
