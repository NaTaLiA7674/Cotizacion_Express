# FE-ADR-005: Playwright para E2E de TASK-057

Se usa `@playwright/test` para los recorridos `test_ac004_emission_pdf`, `test_ac008_portal_response`, `test_ac012_conversion` y `test_actg002_send`; los tests se omiten explícitamente si no hay `E2E_BASE_URL` o staging disponible.
