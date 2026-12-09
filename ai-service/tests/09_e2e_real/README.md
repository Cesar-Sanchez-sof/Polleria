# 09 · End-to-End real

- **Tipo:** End-to-End con servicios reales (sin mocks); fuera de pytest.
- **Objetivo:** comprobar de extremo a extremo, con los servicios reales, que Modelo R responde preguntas representativas y comparar sus resultados con referencias Gold sobre la réplica congelada.
- **Base de datos:** réplica congelada 127.0.0.1:5455/erp_congelada (0ab3f2b2…) (aislamiento verificado antes de los casos).
- **Evaluador:** [`ejecutar_e2e_real.py`](ejecutar_e2e_real.py) · casos: [`casos_e2e.json`](casos_e2e.json) · reutiliza [`scripts/eval/e2e_modelo_r.py`](../../scripts/eval/e2e_modelo_r.py) (contrato del proxy) y `comparar_modelo_r_60.compare` (EX).

## Resultado de la última ejecución

[`resultados/09_e2e_real.html`](resultados/09_e2e_real.html) · 2026-12-08 22:50 -0500 · commit base aef515f · perfil final · adaptador xiyansql_v17_json_v10_balanced_full

| Escenarios | Aprobados | Fallidos | Duración | Costo estimado |
|---|---|---|---|---|
| 10 | 9 | 1 | 102.52 s | US$ 0.0072 |

| E2E | Escenario | Ruta | Resultado |
|---|---|---|---|
| E2E-01 | Ventas: importe de comprobantes emitidos | `entrenada` | PASS |
| E2E-02 | Compras: total por proveedor | `entrenada` | PASS |
| E2E-03 | Inventario: ajustes por producto | `ampliada` | PASS |
| E2E-04 | Caja: egresos manuales por caja | `ampliada` | PASS |
| E2E-05 | Contabilidad: asientos registrados por diario | `ampliada` | PASS |
| E2E-06 | RAG y métricas: margen bruto contable | `metrica` | PASS |
| E2E-07 | Consulta compuesta: pedidos frente a kardex | `ampliada` | FAIL |
| E2E-08 | Comparación de periodos: cobros con Yape | `None` | PASS |
| E2E-09 | Sin datos: diferencias de cierre sin sesiones | `ampliada` | PASS |
| E2E-10 | Rechazo seguro: solicitud de escritura | `None` | PASS |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`e2e_resultados.json`](resultados/e2e_resultados.json) · [`metadatos.json`](resultados/metadatos.json)

## Ejecutar (PowerShell, desde la raíz del repositorio)

Consume la API de OpenAI (≈ US$ 0,01 por corrida). Requiere, en este orden:
1. Réplica congelada: `wsl -e bash -c "cd '/mnt/<ruta>/eval/sql/results/modelo_r_comparacion_robust' && ~/erp_eval_pg/venv/bin/python preparar_replica_congelada.py iniciar"`
2. XiYanSQL: `cd ai-service; .\scripts\perf\iniciar_xiyan.ps1 -Warmup -QueueWait 10`
3. FastAPI apuntando SOLO a la réplica (en otra ventana): `cd ai-service; $env:DATABASE_URL_READONLY='postgresql://xiyansql_readonly@127.0.0.1:5455/erp_congelada'; .\scripts\perf\iniciar_ai_service.ps1 -Modo optimizado -UsuarioEvaluador '1,90001,90002' -ExplainEffort low -Adaptador v17 -Perfil final`
4. Evaluador:
```powershell
$env:PYTHONPATH='ai-service/src'; ai-service\.venv\Scripts\python.exe ai-service\tests\09_e2e_real\ejecutar_e2e_real.py
```
El evaluador aborta si la consulta de control no confirma la réplica (13 mesas; Neon tiene 14).
No se ejecuta con pytest: su nombre no empieza por `test_`.
