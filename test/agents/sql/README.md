# Evaluación de agentes SQL

Esta carpeta contiene los casos de evaluación, el evaluador y los reportes:

- `evaluate_agents.py`: evalúa Gemini y/o Groq con los proveedores habilitados.
- `benchmark_cases_350.json`: suite de 350 casos, con su lista en `casos`.
- `generate_benchmark_suite.py`: generador canónico, que valida cada caso contra la allowlist y el validador SQL del agente antes de guardar.
- `generate_suite.js`: lanzador de Node.js del generador canónico.
- `test_generate_benchmark_suite.py`: pruebas offline de alcance, balance y validez de los casos generados.
- `test_evaluate_agents.py`: pruebas offline de EM, comparación de resultados y VES.
- `reports/<número>_report_<agente>.md`: reporte acumulado identificado por número.
- `results/<número>_report_<agente>.json`: datos acumulados de ese número de reporte.
- `results/<número>_report_<fecha>.json`: resultados detallados de cada corrida.

## Ejecución rápida

Desde la raíz del proyecto y con el entorno virtual activado:

```powershell
python -m test.agents.sql.evaluate_agents --report-number 4
```

También se puede seleccionar un solo proveedor:

```powershell
python -m test.agents.sql.evaluate_agents --report-number 4 --provider groq
python -m test.agents.sql.evaluate_agents --report-number 4 --provider gemini

# Ejecutar los casos 1-20 y luego continuar con los casos 21-40.
# El mismo número acumula tandas y reemplaza IDs repetidos.
python -m test.agents.sql.evaluate_agents --report-number 4 --provider groq --start-at 1 --limit 20
python -m test.agents.sql.evaluate_agents --report-number 4 --provider groq --start-at 21 --limit 20

# Ejecutar únicamente los casos 1, 5, 9 y 11
python -m test.agents.sql.evaluate_agents --report-number 5 --provider gemini --cases 1 5 9 11
```

`--cases` recibe posiciones desde 1 y conserva el orden indicado; no se combina con `--start-at` ni `--limit`.
`--report-number` es obligatorio: repite el mismo número para continuar un reporte y usa otro para iniciar uno independiente. Los archivos llevan el número al inicio, por ejemplo `3_report_gemini_flash_3.5_lite.md`. En este workspace los números 1–3 ya tienen reportes Markdown; el 4 es el siguiente libre. El evaluador solo acumula desde el JSON de ese número; para reiniciarlo, elimina su JSON y Markdown numerados. Las corridas históricas no restauran sus casos. Si ya existe un Markdown con ese número pero no su JSON, el evaluador protege el archivo y pide usar otro número.

Configura las credenciales en `agents-service/.env` o en el entorno: `GROQ_API_KEY` y/o `GEMINI_API_KEY`, `DATABASE_URL_READONLY`, `AGENTS_SERVICE_INTERNAL_TOKEN` y `AI_ASSISTANT_IDENTITY_KEY`. El evaluador usa la configuración del servicio y no carga la `DATABASE_URL` de escritura del ERP. Asegúrate de que `DATABASE_URL_READONLY` use un rol PostgreSQL de solo lectura. No introduzcas claves API en la consola; revoca cualquier clave que se haya expuesto y actualízala en `agents-service/.env`.

El benchmark reporta **EM** (coincidencia exacta de SQL), **EX** (comparación de resultados ejecutados) y **VES** (eficiencia relativa de ejecución). Muestra la SQL gold y la generada, junto con las respuestas (filas devueltas), en consola y en los informes acumulados y detallados. **TS** se informa como `N/D` porque la configuración actual no contiene bases o estados alternativos para una suite de pruebas. Para definiciones, configuración y regeneración de casos, consulta [execution.md](execution.md).

La suite se distribuye por igual entre ventas, compras, caja, inventario y contabilidad. El JSON incluido es estático y actualmente cubre enero-octubre de 2026; ejecutar la evaluación no cambia esas fechas. Al regenerar, se eligen los 10 meses completos anteriores al día de generación y se excluye el mes en curso. El generador no consulta PostgreSQL para comprobar que haya registros en cada periodo. Generar o probar la suite no hace llamadas a Groq/Gemini ni a PostgreSQL.

Con el límite diario de Groq de 50 peticiones, usa tandas de hasta 25 casos para reservar margen al único reintento automático de cada petición. Conserva el mismo número de reporte; por ejemplo, usa `--report-number 4 --provider groq --start-at 1 --limit 25` y continúa con `--report-number 4 --provider groq --start-at 26 --limit 25`.

`--start-at` usa numeración desde 1: para evaluar los casos 0-19 por índice, se usa `--start-at 1 --limit 20`; la tanda siguiente se inicia con `--start-at 21 --limit 20`.

Las métricas pueden probarse sin credenciales ni conexión a la base:

```powershell
python -m unittest test.agents.sql.test_evaluate_agents test.agents.sql.test_generate_benchmark_suite
```
