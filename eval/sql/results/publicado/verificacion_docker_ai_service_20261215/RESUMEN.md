# Verificación de la imagen Docker de ai-service (2026-12-15)

ERP: rama `feature/ablacion-sin-adaptador`, commit `aee50b9`. El repo no se modificó: el build se hizo sobre una copia en `~/erp_docker_build`, borrada al final.

| Paso | Resultado | Evidencia |
|---|---|---|
| Docker | 29.10.2 (buildx 0.39.1), Engine desde el repositorio oficial de Docker | 01_docker_instalacion.txt |
| Copia del repo | 1.3 GB en 240 s (sin node_modules, .next, .git) | 02_copia_y_build_consola.txt |
| Build | OK en 269 s. Contexto de 9.15 MB: el `Dockerfile.dockerignore` sí se aplica | 03_build.log |
| Imagen | polleria-ai-service:v1, ID 255a5e24cdb9, 1.12 GB en disco (253 MB de contenido) | 04_imagen.txt, 04_imagen_inspect.json |
| Pruebas sin red | 815 passed, 7 skipped, 4 failed, 1 error, 1051 subtests passed | 05_pruebas.txt |
| Fallo no previsto | test_gold_semantics::test_sold_units_reference_counts_only_closed_orders: el `.dockerignore` excluye `eval/sql/results/` (salvo `publicado/`) y la prueba lee `eval/sql/results/modelo_r_compuestas_v2/reservado/referencias.json`, que está versionado en develop y main | 05b_diagnostico_fallo_extra.txt |
| Nivel 1, 7 corridas | EX oficial 81.877 ± 0.986, TS 66.776 ± 0.786. "Coincide con resumen.json" | 06_nivel1_por_caso.txt |
| Nivel 1, sin adaptador | EX oficial 82.00 frente a 70.57, TS 66.29 frente a 48.86, McNemar p = 1.13e-10 (EX). "Coincide con resumen.json" | 07_nivel1_sin_adaptador.txt |
| Limpieza | ~/erp_docker_build borrado; imagen conservada | 08_limpieza.txt |
