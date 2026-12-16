"""Una corrida de estabilidad de Modelo R: reutiliza ai-service/scripts/eval/ejecutar_modelo_r_60.py SIN modificarlo.

Envoltorio solo de evaluacion (no cambia el servicio ni el ejecutor):
- registra cada llamada real a OpenAI (tokens y costo devueltos por el proveedor) en presupuesto.jsonl y detiene el
  proceso ANTES de una llamada si el gasto acumulado de toda la evaluacion alcanza el corte (EST_CORTE_USD);
- EST_SIN_EXPLICACION=1: sustituye la explicacion generativa por un texto determinista con los mismos marcadores
  (render_verified). La explicacion se genera despues de ejecutar el SQL: no interviene en la ruta ni en el SQL.
"""

from __future__ import annotations

import json
import os
import sys
import time
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parents[3] / "ai-service"
sys.path.insert(0, str(SERVICE / "src"))
sys.path.insert(0, str(SERVICE / "scripts" / "eval"))

from ai_service.explanation.markers import render_verified  # noqa: E402
from ai_service.orchestrator import model_calls  # noqa: E402

LEDGER = Path(os.environ["EST_LEDGER"]) if os.environ.get("EST_LEDGER") else HERE / "presupuesto.jsonl"
CORTE = Decimal(os.environ.get("EST_CORTE_USD", "1.30"))
CORRIDA = os.environ.get("EST_CORRIDA", "?")


def spent() -> Decimal:
    if not LEDGER.exists():
        return Decimal("0")
    return sum((Decimal(json.loads(l)["costo"]) for l in LEDGER.read_text(encoding="utf-8").splitlines() if l.strip()),
               Decimal("0"))


_total = [spent()]
_original_call = model_calls.ModelGateway.call


def metered_call(self, trace_id, entrada):
    if _total[0] >= CORTE:
        print(f"PRESUPUESTO: corte alcanzado ({_total[0]} USD >= {CORTE}); corrida {CORRIDA} detenida", flush=True)
        os._exit(5)  # los resultados ya escritos (una linea por caso) se conservan
    response = _original_call(self, trace_id, entrada)
    cost = Decimal(str(response.costo_estimado))
    _total[0] += cost
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"corrida": CORRIDA, "t": round(time.time(), 1), "tarea": entrada.tarea,
                             "tokens_entrada": response.tokens_entrada, "tokens_salida": response.tokens_salida,
                             "costo": str(cost)}) + "\n")
    return response


model_calls.ModelGateway.call = metered_call

if os.environ.get("EST_SIN_EXPLICACION") == "1":
    def deterministic_explain(self, *, figures, text_labels=None, **_kw):
        return render_verified("Resultado: " + " ".join("{{%s}}" % f.marcador for f in figures) + ".", figures, text_labels)

    model_calls.LlmBackedExplainer.explain = deterministic_explain

import ejecutar_modelo_r_60  # noqa: E402

if __name__ == "__main__":
    sys.exit(ejecutar_modelo_r_60.main())
