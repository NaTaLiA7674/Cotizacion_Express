from dataclasses import dataclass


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    user_id: str
    role: str
    correlation_id: str
    must_change_password: bool = False

    @property
    def is_admin(self) -> bool:
        return self.role == "BUSINESS_ADMIN"

    @property
    def seller_id(self) -> str:
        return self.user_id
