import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("e2e_real", HERE / "ejecutar_e2e_real.py")
assert spec and spec.loader
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def test_sold_units_reference_counts_only_closed_orders():
    cases = json.loads((HERE / "casos_e2e.json").read_text(encoding="utf-8"))["casos"]
    case = next(case for case in cases if case["e2e"] == "E2E-07")
    _, sql = runner.gold_for(case)
    assert "so.status = 'Closed'" in sql
    assert "so.status <> 'Cancelled'" not in sql
