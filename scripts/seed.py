import os
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.application.catalog_service import CatalogService
from app.application.customer_service import CustomerService
from app.application.quote_service import QuoteService
from app.application.tenant_context import TenantContext
from app.infrastructure.db import models
from app.infrastructure.db.base import metadata
from app.infrastructure.db.session import SessionLocal, engine, utc_now
from app.infrastructure.security.password_hasher import PasswordHasher
from app.settings import get_settings

TENANTS = (
    {
        "slug": "alfa",
        "razon_social": "Empresa Demo Alfa S.A.S.",
        "nit": "900000001",
        "email_contacto": "contacto@alfa.test",
        "admin_email": "admin@alfa.test",
        "seller_email": "vendedor@alfa.test",
    },
    {
        "slug": "beta",
        "razon_social": "Empresa Demo Beta S.A.S.",
        "nit": "900000002",
        "email_contacto": "contacto@beta.test",
        "admin_email": "admin@beta.test",
        "seller_email": "vendedor@beta.test",
    },
)


def stable(kind: str, key: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"cotizacion-express/{kind}/{key}"))


def ensure_user(db, user_id: str, tenant_id: str | None, email: str, full_name: str, role: str, password: str) -> str:
    current = db.execute(select(models.users.c.id).where(models.users.c.email == email.lower())).scalar_one_or_none()
    if current:
        return current
    now = utc_now()
    db.execute(
        models.users.insert().values(
            id=user_id,
            tenant_id=tenant_id,
            email=email.lower(),
            password_hash=PasswordHasher().hash(password),
            full_name=full_name,
            role=role,
            state="ACTIVE",
            created_at=now,
            updated_at=now,
        )
    )
    return user_id


def ensure_tenant(db, config: dict, password: str) -> tuple[str, str, str]:
    tenant_id = stable("tenant", config["slug"])
    admin_id = stable("user", config["admin_email"])
    seller_id = stable("user", config["seller_email"])
    current = db.execute(select(models.tenants.c.id).where(models.tenants.c.nit == config["nit"])).scalar_one_or_none()
    if not current:
        now = utc_now()
        db.execute(
            models.tenants.insert().values(
                id=tenant_id,
                razon_social=config["razon_social"],
                nit=config["nit"],
                email_contacto=config["email_contacto"],
                activo=1,
                created_at=now,
                updated_at=now,
            )
        )
        db.execute(models.tenant_settings.insert().values(tenant_id=tenant_id))
    else:
        tenant_id = current
    ensure_user(db, admin_id, tenant_id, config["admin_email"], "Admin " + config["slug"].title(), "BUSINESS_ADMIN", password)
    ensure_user(db, seller_id, tenant_id, config["seller_email"], "Vendedor " + config["slug"].title(), "SELLER", password)
    db.commit()
    return tenant_id, admin_id, seller_id


def ensure_catalog(db, context: TenantContext) -> tuple[str, str]:
    catalog = CatalogService(db)
    category_id = stable("category", context.tenant_id)
    tax_id = stable("tax", context.tenant_id)
    item_id = stable("item", context.tenant_id)
    existing_category_id = db.execute(
        select(models.categories.c.id).where(
            models.categories.c.tenant_id == context.tenant_id, models.categories.c.name == "Servicios"
        )
    ).scalar_one_or_none()
    if existing_category_id:
        category_id = existing_category_id
    else:
        created = catalog.create_category(context, SimpleNamespace(name="Servicios", position=1))
        category_id = created["id"]
    if not db.execute(
        select(models.taxes.c.id).where(models.taxes.c.tenant_id == context.tenant_id, models.taxes.c.name == "IVA 19%")
    ).scalar_one_or_none():
        created = catalog.create_tax(context, SimpleNamespace(name="IVA 19%", rate="19.00", active=True))
        tax_id = created["id"]
    else:
        tax_id = db.execute(
            select(models.taxes.c.id).where(models.taxes.c.tenant_id == context.tenant_id, models.taxes.c.name == "IVA 19%")
        ).scalar_one()
    if not db.execute(
        select(models.catalog_items.c.id).where(
            models.catalog_items.c.tenant_id == context.tenant_id, models.catalog_items.c.sku == "SERV-001"
        )
    ).scalar_one_or_none():
        catalog.create_item(
            context,
            SimpleNamespace(
                category_id=category_id,
                sku="SERV-001",
                name="Servicio profesional",
                description="Servicio de demostración",
                reference="DEMO",
                unit="unidad",
                unit_price="100000.00",
                default_tax_id=tax_id,
                active=True,
            ),
        )
    return category_id, tax_id


def ensure_customer(db, context: TenantContext, slug: str) -> str:
    nit = f"800{slug.encode('utf-8').hex()[:6]}"
    normalized = nit.upper()
    current = db.execute(
        select(models.customers.c.id).where(
            models.customers.c.tenant_id == context.tenant_id,
            models.customers.c.identification_normalized == normalized,
        )
    ).scalar_one_or_none()
    if current:
        return current
    created = CustomerService(db).create(
        context,
        SimpleNamespace(
            nombre=f"Cliente Demo {slug.title()}",
            customer_type="PERSONA",
            nit=nit,
            email=f"cliente@{slug}.test",
            telefono="+57000000000",
            direccion="Calle Demo 1",
        ),
    )
    return created["id"]


def ensure_quote(db, context: TenantContext, customer_id: str, seller_id: str) -> str:
    current = db.execute(
        select(models.quote_versions.c.id).where(models.quote_versions.c.tenant_id == context.tenant_id)
    ).scalar_one_or_none()
    if current:
        return current
    payload = SimpleNamespace(
        customer_id=customer_id,
        seller_id=seller_id,
        lines=[
            SimpleNamespace(
                description="Servicio profesional",
                unit="unidad",
                quantity=2,
                unit_price=SimpleNamespace(amount="100000.00", currency="COP"),
                tax_rate="19.00",
            )
        ],
        additional_charges=[],
        global_discount=None,
        conditions="Pago contado",
        notes="Cotización de ejemplo generada por el seed",
    )
    service = QuoteService(db, get_settings())
    quote = service.create(context, payload)
    service.issue(context, quote["id"], 1, None)
    return quote["id"]


def main() -> None:
    platform_password = os.environ.get("SEED_PLATFORM_PASSWORD")
    tenant_password = os.environ.get("SEED_TENANT_PASSWORD")
    if not platform_password or not tenant_password:
        raise SystemExit("Definir SEED_PLATFORM_PASSWORD y SEED_TENANT_PASSWORD antes de ejecutar el seed")

    metadata.create_all(engine)
    created = {"tenants": 0, "quotes": 0}
    with SessionLocal() as db:
        ensure_user(
            db,
            stable("user", "platform-admin"),
            None,
            "platform@cotizacion.test",
            "Platform Admin",
            "PLATFORM_ADMIN",
            platform_password,
        )
        for config in TENANTS:
            tenant_id, admin_id, seller_id = ensure_tenant(db, config, tenant_password)
            context = TenantContext(
                tenant_id=tenant_id,
                user_id=admin_id,
                role="BUSINESS_ADMIN",
                correlation_id="seed",
            )
            seller_context = TenantContext(
                tenant_id=tenant_id,
                user_id=seller_id,
                role="SELLER",
                correlation_id="seed",
            )
            ensure_catalog(db, context)
            customer_id = ensure_customer(db, seller_context, config["slug"])
            ensure_quote(db, seller_context, customer_id, seller_id)
            created["tenants"] += 1
            created["quotes"] += 1
        db.commit()
    print(f"Seed idempotente OK: {created['tenants']} tenants, {created['quotes']} cotizaciones")


if __name__ == "__main__":
    main()
