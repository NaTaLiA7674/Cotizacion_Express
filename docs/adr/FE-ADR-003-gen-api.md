# FE-ADR-003: openapi-typescript + yaml para gen:api

`npm run gen:api` genera tipos desde `docs/api/openapi.yaml` y extrae ejemplos a mocks cuando el archivo exista; mientras tanto usa tipos y fixtures manuales derivados de `API_CONTRACTS.md`.
