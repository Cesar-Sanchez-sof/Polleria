import importlib.util
from pathlib import Path


spec = importlib.util.spec_from_file_location("langsmith_runner", Path(__file__).with_name("ejecutar_langsmith.py"))
assert spec and spec.loader
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def test_dates_and_documented_cost_rule_are_not_business_figures():
    text = (
        "Del 01/11/2026 al 26/11/2026 se registró S/ 9.90. "
        "El costo de ventas es una estimación (40 % del subtotal de cada venta)."
    )
    assert runner.fidelity(text, [{"valor": "9.90"}], "Ventas de noviembre de 2026")


def test_undocumented_number_still_fails_fidelity():
    assert not runner.fidelity("El saldo fue S/ 999.00", [{"valor": "9.90"}], "Saldo de noviembre de 2026")
