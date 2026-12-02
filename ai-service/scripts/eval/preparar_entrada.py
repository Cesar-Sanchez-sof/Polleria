"""Entrada aislada del benchmark para el pipeline: solo id, modulo, dificultad y pregunta (nunca Gold).

    python preparar_entrada.py --ref 32e286f --salida <dir>/casos_350_entrada.json [--desde 1 --hasta 350]
"""
import argparse
import collections
import hashlib
import json
import subprocess
import sys

PATH = "eval/sql/benchmark_cases_350.json"
FIELDS = ("id", "modulo", "dificultad", "pregunta")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--desde", type=int, default=1)
    ap.add_argument("--hasta", type=int, default=350)
    a = ap.parse_args()
    commit = subprocess.run(["git", "rev-parse", a.ref], capture_output=True, text=True, check=True).stdout.strip()
    raw = subprocess.run(["git", "show", f"{commit}:{PATH}"], capture_output=True, check=True).stdout
    lf = raw.replace(b"\r\n", b"\n")
    data = json.loads(raw)
    ids = [c["id"] for c in data["casos"]]
    if len(ids) != len(set(ids)):
        sys.exit("IDs duplicados en el benchmark.")
    wanted = {f"TEST-{i:03d}" for i in range(a.desde, a.hasta + 1)}
    if not wanted <= set(ids):
        sys.exit(f"Faltan IDs: {sorted(wanted - set(ids))[:5]}")
    casos = sorted(({k: c[k] for k in FIELDS} for c in data["casos"] if c["id"] in wanted), key=lambda c: c["id"])
    out = {"origen": f"{commit}:{PATH}", "commit": commit, "sha256_tal_cual": hashlib.sha256(raw).hexdigest(),
           "sha256_lf": hashlib.sha256(lf).hexdigest(), "sha256_crlf": hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest(),
           "total": len(casos), "distribucion_dificultad": dict(collections.Counter(c["dificultad"] for c in casos)),
           "distribucion_modulo": dict(collections.Counter(c["modulo"] for c in casos)), "casos": casos}
    text = json.dumps(out, ensure_ascii=False, indent=1)
    if any(t in text for t in ("sql_gold", "tablas_esperadas", "gold_rows", "SELECT ")):
        sys.exit("La entrada contiene campos de referencia: abortado.")
    with open(a.salida, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"[ENTRADA] {len(casos)} casos de {commit[:8]} | {out['distribucion_dificultad']} | sha_crlf {out['sha256_crlf'][:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
