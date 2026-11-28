---
id: ADR-017
titulo: Configuración con pydantic-settings
estado: Aceptada
spec_ref: SPEC-001 v0.3 FROZEN / ADR-002
---

Usar `pydantic-settings==2.6.1` para cargar y validar variables de entorno en `app/settings.py`, manteniendo secretos como `SecretStr` y fuera de logs.
