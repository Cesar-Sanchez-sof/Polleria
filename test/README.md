# Test layout

| Folder | Purpose | Command |
|---|---|---|
| `unit/` | Isolated tests of services, rules and utilities | `npm run test:unit` |
| `black-box/` | API contracts and characterization tests (behavior only) | `npm run test:black-box` |
| `white-box/` | Tests aware of internals: architecture rules, concurrency | `npm run test:white-box` |
| `functional/` | Playwright end-to-end user flows | `npm run test:e2e` |
| `integration/` | Multi-module flows | `npm run test:integration` |
| `smoke/` | Quick sanity checks against a running app/DB | `npm run test:smoke`, `npm run test:smoke:hr` |
| `load/` | Load and stress (k6, local stress suite) | `npm run test:load:local` |
| `agents/` | AI agent evaluations (SQL, report interpretation) | see `agents/README.md` |

## Reportes PDF

Los reportes generales de ejecución quedan bajo `test/reports/`; los informes de carga quedan bajo `test/load/reports/`. Los reportes específicos de white-box y smoke se guardan junto a sus códigos. Las pruebas Vitest y Playwright incluyen conteos y fallos; los smoke incorporan su resumen; la carga añade las métricas del reporte Markdown/JSON. CPU y RAM de carga corresponden al host donde corre el generador Node, no al servicio remoto ni a Neon.

Los archivos JSON predeterminados de Vitest y Playwright quedan en `test/`; los artefactos adjuntos de Playwright quedan en `test/playwright-results/`.
