# Seguridad de las pruebas del ERP (2026-11-30)

## 1. Qué ocurrió

**La ejecución:** el 2026-11-30, entre las 07:05:04 y las 07:05:20, se ejecutó la suite completa del ERP (`npx vitest run`) dos veces.
- La base de datos apuntaba a un puerto local inaccesible.
- Los tokens de servicios de pago estaban vacíos.

**Lo que se protegió:**
- No se tocaron datos productivos.
- No se llamó a ningún servicio de pago.
- La prueba de Mercado Pago intentó conectarse a la base y el bloqueo lo impidió.

**Lo que sí ocurrió:** dos pruebas de compañeros escriben en **archivos reales del proyecto**.

| Prueba | Archivo afectado | Mecanismo |
|---|---|---|
| `test/module-settings.test.ts` | `data/restaurant-config.json` (versionado): nombre comercial, teléfono y pie de ticket | `lib/services/restaurant-config.service.ts` escribe el respaldo local `data/restaurant-config.json` (`CONFIG_FILE_PATH = process.cwd()/data/...`). La prueba no simula `fs` |
| `test/document-lookup-s3.test.ts` | 23 archivos en `public/storage/comprobantes/{boletas,facturas,yape-vouchers}/2026/11/30/` (ignorados por git) | Usa `lib/services/s3-storage.service.ts` **real**, sin simulación. Sin credenciales de AWS cae al respaldo local y escribe en `public/storage/comprobantes/…`. **Con credenciales de AWS en el entorno intentaría subir al bucket real** |

## 2. Restauración y comprobación de que no se perdió nada

- **`data/restaurant-config.json`:** se restauró con `git restore` a `HEAD`. **No tenía modificaciones locales antes de la prueba:**
  - el `git status` del inicio de la sesión no lo incluía. La lista de modificados pasaba de `components/…` a `lib/…` sin ningún `data/…`;
  - el inventario hecho poco antes de la ejecución (≈06:50) contaba como «otros» solo `ai-service/.gitignore` y `ai-service/pyproject.toml`;
  - su hora de modificación (07:05:17) coincide con la ejecución.

  Restaurarlo no eliminó ningún cambio previo. Hoy `git status -- data/` está vacío.
- **Los 23 archivos y las 3 carpetas fechadas** se borraron solo si su **hora de creación** estaba entre 07:05:00 y 07:05:20 (comprobado con `stat %W`). No se tocó ningún otro archivo de `public/storage`.

## 3. Reglas aplicadas desde entonces

- **No se vuelve a ejecutar la suite general del ERP sobre el árbol real.**
- **En la rama actual, solo `npx vitest run lib/ai-assistant`.** Son 5 archivos con funciones puras y `fetch` simulado. No usan Prisma ni servicios de almacenamiento; `modules.test.ts` solo **lee** `ai-service/knowledge/erp_modules_v1.json`. Las copias de pruebas del respaldo se guardan con la extensión `.respaldo` para que vitest no las recoja. Se ejecuta con:

  ```bash
  DATABASE_URL="postgresql://bloqueado@127.0.0.1:9/bloqueado" npx vitest run lib/ai-assistant
  ```

- **En el ensayo de integración con `develop`:** `npx vitest run test/unit/ai-assistant` dentro del **worktree temporal**, un directorio aislado que se elimina al terminar.
- **Pruebas excluidas por riesgo** (pertenecen a otros módulos y no son necesarias para Modelo R):
  - `test/module-settings.test.ts` y `test/restaurant-config-persistence.test.ts`: escriben en `data/`;
  - `test/document-lookup-s3.test.ts`: escribe en `public/storage` y podría usar S3 real;
  - `test/mercadopago.test.ts`: intenta conectarse a la base;
  - `test/e2e-full-flow.test.ts`;
  - las de `test/integration/` y `test/black-box/` de `develop`, que necesitan una base de datos.
- **En `develop`, `npm run dev` y `npm start`** ejecutan antes `tsx prisma/seed.ts --auto` (`predev`/`prestart`). No deben ejecutarse con la URL de Neon de producción.

## 4. Recomendación para el equipo (sin modificar su código)

- Que `restaurant-config.service.ts` reciba la ruta del respaldo por variable de entorno (por ejemplo `RESTAURANT_CONFIG_PATH`) y que las pruebas apunten a un directorio temporal (`os.tmpdir()`).
- Que `document-lookup-s3.test.ts` simule `s3-storage.service` o fije un directorio temporal, y que vacíe las credenciales de AWS dentro de la prueba.
- Si quieren ejecutar la suite completa con seguridad:
  1. hacerlo en un clon o worktree desechable;
  2. con `DATABASE_URL` hacia una base local de pruebas;
  3. sin variables de AWS, Mercado Pago ni SUNAT.
