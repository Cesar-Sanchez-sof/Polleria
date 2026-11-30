"""Sincronización del conocimiento RAG con el ERP: huellas, manifiesto versionado y diferencias (sin red salvo PostgreSQL
de solo lectura, y solo si se pide).

Fuentes con huella (SHA-256 de un texto canónico):
- ``prisma``: cada modelo de ``prisma/schema.prisma`` mapeado a una tabla autorizada (campos, tipos, ``@map``).
- ``pg``: esquema real de cada tabla autorizada (columnas, tipos, nulabilidad), FK entre tablas autorizadas y valores de
  sus enums (``pg_catalog``; nunca filas). Solo se registran nombres de columnas AUTORIZADAS; del resto, solo un hash.
- ``allowlist``, ``modulos`` (erp_modules_v1.json), ``reglas`` (business_rules_v2.json).
- ``archivos``: archivos del ERP citados en la ``fuente`` de los documentos (servicios, rutas, componentes).
- ``documentos``: cada documento del corpus (contenido) y sus dependencias (tablas, columnas, archivos).

``comparar(anterior, actual)`` devuelve qué fuentes cambiaron y qué documentos quedan afectados (actualización
incremental: solo esos se revisan). ``validar`` comprueba que cada documento nombra solo tablas y columnas autorizadas y
existentes y que los valores de enum que cita existen. Nada de esto indexa datos personales ni valores transaccionales.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

MANIFEST_VERSION = "manifiesto-conocimiento-v1"
_FILE_RE = re.compile(r"\b((?:lib|app|components|prisma)/[\w\-./\[\]]+\.(?:tsx|ts|prisma))\b")
# Fragmentos de esquema del corpus v1: "Tabla x: ... Columnas: a (desc), b, c."
_TABLE_COLUMNS_RE = re.compile(r"Tabla (\w+):.*?Columnas: (.+?)\.(?:\s|$)", re.S)
_COL_RE = re.compile(r"\b([a-z_]+)\.([a-z_]+)\b")


def sha(text: str | bytes) -> str:
    data = text.encode("utf-8") if isinstance(text, str) else text
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def canon(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


# ------------------------------------------------------------------ Prisma
def prisma_models(schema_text: str, tables: Iterable[str]) -> dict[str, str]:
    """Huella por tabla autorizada del bloque ``model`` que la mapea (``@@map("tabla")``)."""
    wanted = set(tables)
    out: dict[str, str] = {}
    for match in re.finditer(r"^model\s+(\w+)\s*\{(.*?)^\}", schema_text, flags=re.S | re.M):
        body = match.group(2)
        mapped = re.search(r'@@map\("([^"]+)"\)', body)
        table = mapped.group(1) if mapped else match.group(1)
        if table in wanted:
            lines = [re.sub(r"\s+", " ", line.split("//")[0]).strip() for line in body.splitlines()]
            out[table] = sha("\n".join(sorted(l for l in lines if l)))
    return out


# ------------------------------------------------------------------ PostgreSQL (solo lectura, solo catálogo)
_PG_COLUMNS = ("SELECT table_name, column_name, data_type, udt_name, is_nullable FROM information_schema.columns "
               "WHERE table_schema = 'public' AND table_name = ANY(%s) ORDER BY table_name, ordinal_position")
_PG_FKS = ("SELECT c.conrelid::regclass::text, a.attname, c.confrelid::regclass::text, af.attname FROM pg_constraint c "
           "JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey) "
           "JOIN pg_attribute af ON af.attrelid = c.confrelid AND af.attnum = ANY(c.confkey) WHERE c.contype = 'f'")
_PG_ENUMS = ("SELECT t.typname, array_agg(e.enumlabel ORDER BY e.enumsortorder) FROM pg_type t "
             "JOIN pg_enum e ON e.enumtypid = t.oid GROUP BY t.typname")


def pg_snapshot(connection, grants: Mapping[str, Sequence[str]]) -> dict:
    """Esquema real de las tablas autorizadas. ``connection`` debe ser de solo lectura (se comprueba)."""
    if connection.execute("SHOW transaction_read_only").fetchone()[0] != "on":
        raise RuntimeError("La conexión no es de solo lectura.")
    tables = sorted(grants)
    columns: dict[str, dict] = {t: {} for t in tables}
    hidden: dict[str, list] = {t: [] for t in tables}
    udt: dict[tuple[str, str], str] = {}
    for table, column, dtype, udt_name, nullable in connection.execute(_PG_COLUMNS, (tables,)).fetchall():
        if column in grants.get(table, ()):
            columns[table][column] = {"tipo": dtype if dtype != "USER-DEFINED" else udt_name, "nulo": nullable == "YES"}
            if dtype == "USER-DEFINED":
                udt[(table, column)] = udt_name
        else:
            hidden[table].append(sha(f"{column}:{dtype}:{nullable}"))  # sin nombre: no se describe lo no autorizado
    enums = {name: list(values) for name, values in connection.execute(_PG_ENUMS).fetchall()}
    fks = sorted({tuple(x.replace("public.", "").strip('"') for x in row) for row in connection.execute(_PG_FKS).fetchall()})
    fks = [f for f in fks if f[0] in grants and f[2] in grants and f[1] in grants[f[0]] and f[3] in grants[f[2]]]
    return {
        "columnas": columns,
        "no_autorizadas_hash": {t: sha(canon(sorted(h))) for t, h in hidden.items()},
        "fks": [list(f) for f in fks],
        "enums": {f"{t}.{c}": enums.get(u, []) for (t, c), u in sorted(udt.items())},
    }


# ------------------------------------------------------------------ documentos
@dataclass(frozen=True)
class Doc:
    id: str
    texto: str
    tablas: tuple[str, ...] = ()
    fuente: str = ""


def dependencies(doc: Doc, known_tables: Iterable[str]) -> dict:
    known = set(known_tables)
    cols = sorted({f"{t}.{c}" for t, c in _COL_RE.findall(doc.texto) if t in known})
    tables = sorted(set(doc.tablas) | {c.split(".")[0] for c in cols} | {t for t in known if re.search(rf"\b{t}\b", doc.texto)})
    files = sorted(set(_FILE_RE.findall(doc.fuente + " " + doc.texto)))
    return {"tablas": tables, "columnas": cols, "archivos": files}


def build_manifest(*, prisma: Mapping[str, str], pg: Mapping | None, allowlist: str, modules: str, rules: str,
                   files: Mapping[str, str], docs: Sequence[Doc], known_tables: Iterable[str], corpus: str) -> dict:
    known = list(known_tables)
    return {
        "version": MANIFEST_VERSION,
        "corpus": corpus,
        "fuentes": {
            "prisma": dict(sorted(prisma.items())),
            "pg": {"tablas": {t: sha(canon(c)) for t, c in sorted((pg or {}).get("columnas", {}).items())},
                   "no_autorizadas": dict(sorted((pg or {}).get("no_autorizadas_hash", {}).items())),
                   "fks": sha(canon((pg or {}).get("fks", []))),
                   "enums": {k: sha(canon(v)) for k, v in sorted((pg or {}).get("enums", {}).items())}} if pg else None,
            "allowlist": allowlist, "modulos": modules, "reglas": rules,
            "archivos": dict(sorted(files.items())),
        },
        "documentos": {d.id: {"hash": sha(d.texto), **dependencies(d, known)} for d in docs},
    }


def _changed(old: Mapping | None, new: Mapping | None) -> list[str]:
    old, new = old or {}, new or {}
    return sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))


def compare(previous: Mapping, current: Mapping) -> dict:
    """Fuentes que cambiaron y documentos afectados (por contenido propio, tabla, enum o archivo citado)."""
    pf, cf = previous.get("fuentes", {}), current.get("fuentes", {})
    changed_tables = set(_changed(pf.get("prisma"), cf.get("prisma")))
    pg_prev, pg_cur = pf.get("pg") or {}, cf.get("pg") or {}
    changed_tables |= set(_changed(pg_prev.get("tablas"), pg_cur.get("tablas")))
    changed_tables |= {k.split(".")[0] for k in _changed(pg_prev.get("enums"), pg_cur.get("enums"))}
    changed_files = set(_changed(pf.get("archivos"), cf.get("archivos")))
    global_change = [k for k in ("allowlist", "modulos", "reglas") if pf.get(k) != cf.get(k)]
    if pg_prev.get("fks") != pg_cur.get("fks"):
        global_change.append("fks")
    affected: dict[str, list[str]] = {}
    pdocs, cdocs = previous.get("documentos", {}), current.get("documentos", {})
    for doc_id, info in cdocs.items():
        reasons = []
        if doc_id not in pdocs:
            reasons.append("documento nuevo")
        elif pdocs[doc_id]["hash"] != info["hash"]:
            reasons.append("contenido modificado")
        reasons += [f"tabla {t} cambió" for t in info["tablas"] if t in changed_tables]
        reasons += [f"archivo {f} cambió" for f in info["archivos"] if f in changed_files]
        if reasons:
            affected[doc_id] = reasons
    return {"tablas_cambiadas": sorted(changed_tables), "archivos_cambiados": sorted(changed_files),
            "cambios_globales": global_change, "documentos_eliminados": sorted(set(pdocs) - set(cdocs)),
            "documentos_afectados": affected,
            "no_autorizadas_cambiadas": _changed(pg_prev.get("no_autorizadas"), pg_cur.get("no_autorizadas"))}


def validate(docs: Sequence[Doc], grants: Mapping[str, Sequence[str]], pg: Mapping | None = None,
             known_tables: Iterable[str] = ()) -> list[dict]:
    """Errores por documento: columnas no autorizadas o inexistentes, tablas no autorizadas, valores de enum inexistentes."""
    known = set(known_tables) | set(grants)
    real = (pg or {}).get("columnas", {})
    enums = (pg or {}).get("enums", {})
    problems = []
    for doc in docs:
        for table, column in sorted(set(_COL_RE.findall(doc.texto))):
            if table not in known:
                continue
            if table not in grants:
                problems.append({"doc": doc.id, "tipo": "tabla_no_autorizada", "ref": table})
            elif column not in grants[table]:
                problems.append({"doc": doc.id, "tipo": "columna_no_autorizada", "ref": f"{table}.{column}"})
            elif real and column not in real.get(table, {}):
                problems.append({"doc": doc.id, "tipo": "columna_inexistente", "ref": f"{table}.{column}"})
        for table, listed in _TABLE_COLUMNS_RE.findall(doc.texto):
            if table in grants:
                for column in re.findall(r"(?:^|,\s*)(\w+)", re.sub(r"\([^)]*\)", "", listed)):
                    if column not in grants[table]:
                        problems.append({"doc": doc.id, "tipo": "columna_no_autorizada", "ref": f"{table}.{column}"})
        for key, values in enums.items():
            table, column = key.split(".")
            for quoted in re.findall(rf"\b{column}\b[^.;]*?'([A-Za-z]+)'", doc.texto):
                if table in doc.tablas and quoted not in values and quoted[:1].isupper():
                    problems.append({"doc": doc.id, "tipo": "valor_enum_inexistente", "ref": f"{key}='{quoted}'"})
        for table in doc.tablas:
            if table not in grants:
                problems.append({"doc": doc.id, "tipo": "tabla_no_autorizada", "ref": table})
    return problems
