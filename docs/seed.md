# Seed idempotente

`scripts/seed.py` crea datos de demostración sin borrar ni duplicar registros existentes.

## Variables de entorno

| Variable | Obligatoria | Uso |
|---|---|---|
| `SECRET_KEY` | Sí | Configuración de la app (mínimo 16 caracteres) |
| `CSRF_SECRET` | Sí | Configuración de CSRF (mínimo 16 caracteres) |
| `DB_PATH` | No | Ruta SQLite; por defecto `var/cotizacion_express.db` |
| `SEED_PLATFORM_PASSWORD` | Sí | Contraseña del `PLATFORM_ADMIN` |
| `SEED_TENANT_PASSWORD` | Sí | Contraseña de los Admin/Vendedor de los dos tenants |

Las contraseñas solo se leen del entorno: no hay credenciales reales en el repositorio.

## Ejecución

```bash
export SECRET_KEY='valor-largo-local'
export CSRF_SECRET='valor-largo-local'
export SEED_PLATFORM_PASSWORD='contraseña-local-plataforma'
export SEED_TENANT_PASSWORD='contraseña-local-tenant'
python scripts/seed.py
python scripts/seed.py
```

La segunda ejecución debe terminar con el mismo mensaje y no crear duplicados.

## Datos creados

- `PLATFORM_ADMIN`: `platform@cotizacion.test`.
- Tenant Alfa: `admin@alfa.test`, `vendedor@alfa.test`, cliente demo, impuesto `IVA 19%`, categoría `Servicios`, ítem `SERV-001` y una cotización emitida con PDF.
- Tenant Beta: `admin@beta.test`, `vendedor@beta.test`, cliente demo, impuesto `IVA 19%`, categoría `Servicios`, ítem `SERV-001` y una cotización emitida con PDF.

Los IDs son estables por `uuid5`, y las búsquedas de unicidad usan email global, NIT de tenant, NIT de cliente, nombre de impuesto/categoría y SKU.
