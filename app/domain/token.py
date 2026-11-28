import hashlib
import secrets
from uuid import uuid4

from app.domain.ports import TokenGeneratorPort


class TokenService(TokenGeneratorPort):
    @staticmethod
    def opaque(nbytes: int = 32) -> str:
        return secrets.token_urlsafe(nbytes)

    @staticmethod
    def uuid4() -> str:
        return str(uuid4())

    @staticmethod
    def sha256(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @staticmethod
    def short_code() -> str:
        return secrets.token_urlsafe(9)

    @staticmethod
    def public_url(base_url: str, token: str) -> str:
        return f"{base_url.rstrip('/')}/c/{token}"
