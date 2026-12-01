class DomainError(Exception):
    status_code = 500
    title = "Error interno"
    error_type = "internal-error"

    def __init__(self, message: str = "", *, field: str | None = None, code: str | None = None) -> None:
        super().__init__(message or self.title)
        self.message = str(self)
        self.field = field
        self.code = code or self.error_type


class ValidationError(DomainError):
    status_code = 400
    title = "Parámetro inválido"
    error_type = "invalid-parameter"


class UnauthorizedError(DomainError):
    status_code = 401
    title = "No autenticado"
    error_type = "unauthorized"


class ForbiddenError(DomainError):
    status_code = 403
    title = "No autorizado"
    error_type = "forbidden"


class NotFoundError(DomainError):
    status_code = 404
    title = "No encontrado"
    error_type = "not-found"


class CrossTenantAccess(NotFoundError):
    error_type = "cross-tenant-access"


class TokenInvalid(NotFoundError):
    error_type = "invalid-token"


class ConflictError(DomainError):
    status_code = 409
    title = "Conflicto de estado"
    error_type = "state-conflict"


class InvalidStateTransition(ConflictError):
    error_type = "invalid-state-transition"


class VersionConflict(DomainError):
    status_code = 412
    title = "Versión desactualizada"
    error_type = "version-conflict"


class RateLimitExceeded(DomainError):
    status_code = 429
    title = "Demasiadas solicitudes"
    error_type = "rate-limit-exceeded"

    def __init__(self, retry_after: int = 60) -> None:
        super().__init__("Límite de solicitudes excedido")
        self.retry_after = retry_after


class TelegramNotLinked(ConflictError):
    title = "Cliente sin vincular"
    error_type = "telegram-not-linked"


class TelegramDisabled(DomainError):
    status_code = 503
    title = "Telegram deshabilitado"
    error_type = "telegram-disabled"


class TelegramDeliveryFailed(DomainError):
    status_code = 502
    title = "Entrega de Telegram fallida"
    error_type = "telegram-delivery-failed"
