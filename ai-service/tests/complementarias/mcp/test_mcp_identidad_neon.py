"""Paquete de identidad para Neon (MCP-08, fase 8.1): SQL del administrador y ``identidad_neon``, sin red.

Se ejecutan con ``ai-service/.venv-mcp``; en el ``.venv`` de Modelo R se omiten. Neon se simula con
conexiones falsas; las contraseñas son simuladas y se comprueba que no aparecen en salidas ni errores.
"""

from __future__ import annotations

import io
import json
import re
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

pytest.importorskip("mcp", reason="las pruebas del MCP se ejecutan con ai-service/.venv-mcp")
psycopg = pytest.importorskip("psycopg", reason="psycopg solo está en ai-service/.venv-mcp")

from guards import GuardedTestCase  # noqa: E402

from ai_service.mcp_server import identidad_neon as neon  # noqa: E402
from ai_service.mcp_server.erp_identity import psycopg_connect  # noqa: E402

SQL_TEXT = neon.SQL_FILE.read_text(encoding="utf-8")
GUIDE_TEXT = (neon.SQL_FILE.parent / "ADMIN_NEON.md").read_text(encoding="utf-8")
RO_DSN = "postgresql://ro_user:ro-secreto-simulado@ep-prueba-123-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
TEMP = "TemporalSimulada-AbC123xyz789"


class SqlPackageTests(GuardedTestCase):
    def test_static_checks_pass(self):
        failed = [name for name, ok in neon.static_sql_checks(SQL_TEXT) if not ok]
        self.assertEqual(failed, [])

    def test_no_secrets_in_tracked_package(self):
        self.assertEqual(neon.find_secrets(SQL_TEXT), [])
        self.assertEqual(neon.find_secrets(GUIDE_TEXT), [])
        self.assertTrue(neon.find_secrets("x postgresql://u:clave@host/db"))
        self.assertTrue(neon.find_secrets("SCRAM-SHA-256$4096:abc"))

    def test_static_checks_detect_dangerous_changes(self):
        cases = {
            "COMMIT en el bloque": SQL_TEXT.replace("RAISE NOTICE", "COMMIT; RAISE NOTICE"),
            "GRANT a otro rol": SQL_TEXT.replace("GRANT USAGE ON SCHEMA public TO mcp_identity_ro;",
                                                 "GRANT USAGE ON SCHEMA public TO xiyansql_readonly;"),
            "DROP activo": SQL_TEXT + "\nDROP TABLE public.app_user;\n",
            "columna sensible en la vista": SQL_TEXT.replace("u.locked                ", "u.password                ", 1),
            "comprobaciones distintas": SQL_TEXT.replace("SELECT 11, 'vista_mcp_identity_v_no_existe'",
                                                         "SELECT 11, 'otra'", 1),
            "sin marcador": SQL_TEXT.replace(neon.TEMP_PLACEHOLDER, "'x'"),
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertTrue(any(not ok for _, ok in neon.static_sql_checks(text)))

    def test_sections_extracted(self):
        self.assertTrue(neon.section(SQL_TEXT, "PRECHECK").startswith("SELECT 1 AS orden"))
        self.assertTrue(neon.section(SQL_TEXT, "VIEW-SELECT").startswith("SELECT u.id"))


class PasswordAndDsnTests(GuardedTestCase):
    def test_generated_passwords_follow_neon_rules(self):
        for _ in range(300):
            password = neon.generate_password()
            self.assertTrue(neon.password_ok(password))
            self.assertGreaterEqual(len(password), 40)
            self.assertIsNone(re.search(r"['\"\\ ]", password))
        self.assertFalse(neon.password_ok("aaaBBB111cccDDD222eee"))  # 3 iguales seguidos
        self.assertFalse(neon.password_ok("corta1A"))

    def test_endpoint_and_dsn(self):
        _, endpoint, user, password = self.credentials()
        self.assertTrue(endpoint.pooled)
        self.assertEqual(endpoint.direct_host, "ep-prueba-123.us-east-2.aws.neon.tech")
        self.assertEqual((user, password), ("ro_user", "ro-secreto-simulado"))
        dsn = neon.identity_dsn(endpoint, "a/b:c@d", "C:\\certs\\raices.pem")
        self.assertIn("mcp_identity_ro:a%2Fb%3Ac%40d@ep-prueba-123.us-east-2", dsn)
        self.assertIn("sslmode=verify-full", dsn)
        self.assertIn("channel_binding=require", dsn)
        self.assertNotIn("-pooler", dsn)

    def test_identity_connection_never_downgrades_tls(self):
        captured = {}

        class FakeConnection:
            read_only = False

        def fake_connect(dsn, **kwargs):
            captured.update(kwargs)
            return FakeConnection()

        original = psycopg.connect
        psycopg.connect = fake_connect
        try:
            psycopg_connect("postgresql://u:p@h/db?sslmode=verify-full&sslrootcert=system")()
            self.assertNotIn("sslmode", captured)
            psycopg_connect("postgresql://u:p@h/db")()
            self.assertEqual(captured["sslmode"], "require")
        finally:
            psycopg.connect = original

    def credentials(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = Path(folder.name) / ".env"
        env.write_text(f"DATABASE_URL_READONLY={RO_DSN}\n", encoding="utf-8")
        return neon.readonly_credentials(env)


class FakeServer:
    """Simula el endpoint directo de Neon para mcp_identity_ro."""

    def __init__(self, password: str, reject_alter: bool = False, keep_old: bool = False):
        self.password, self.reject_alter, self.keep_old = password, reject_alter, keep_old
        self.accepted = {password}
        self.statements: list[str] = []

    def connect(self, conninfo: str = "", **kwargs):
        from psycopg.conninfo import conninfo_to_dict

        params = {**(conninfo_to_dict(conninfo) if conninfo else {}), **kwargs}
        assert params["sslmode"] == "verify-full" and params["channel_binding"] == "require"
        assert "-pooler" not in params["host"]
        if params["password"] not in self.accepted:
            raise psycopg.OperationalError("password authentication failed")
        return FakeConnection(self)

    def set_password(self, password: str) -> None:
        self.password = password
        self.accepted = {password} | (self.accepted if self.keep_old else set())


class FakeConnection:
    def __init__(self, server: FakeServer):
        self.server, self.pending = server, None
        self.pgconn = type("PGconn", (), {"ssl_in_use": True})()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def close(self):
        pass

    def execute(self, query, params=None):
        if not isinstance(query, str):  # sql.Composed del ALTER ROLE
            self.server.statements.append("ALTER ROLE CURRENT_USER PASSWORD <literal>")
            if self.server.reject_alter:
                raise psycopg.errors.InsufficientPrivilege("permission denied")
            self.pending = re.search(r"'(.*)'", query.as_string(None)).group(1)
        else:
            self.server.statements.append(query)
            if query == "COMMIT" and self.pending:
                self.server.set_password(self.pending)
        result = ("mcp_identity_ro",)

        class Cursor:
            def fetchone(self):
                return result

        return Cursor()


class RotationTests(GuardedTestCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.env = Path(folder.name) / ".env"
        self.env.write_text(f"DATABASE_URL_READONLY={RO_DSN}\n", encoding="utf-8")
        self.pending = Path(folder.name) / "local" / "rotacion_pendiente.txt"

    def rotate(self, server, ignored=True, ask=lambda _p: TEMP):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rows = neon.rotar(connect=server.connect, ask=ask, env_file=self.env, ignored=lambda _p: ignored,
                              choose_root=lambda attempt: (attempt("system"), "system")[1],
                              pending_file=self.pending, sleep=lambda _s: None)
            neon.print_rows("rotar", rows)
        return rows, out.getvalue() + err.getvalue()

    def test_interrupted_rotation_is_recovered_without_asking_again(self):
        _, endpoint, _, _ = neon.readonly_credentials(self.env)
        server = FakeServer("NuevaAplicadaEnNeon-QwE123rty456")  # Neon ya aceptó la nueva; el proceso se cortó
        self.pending.parent.mkdir(parents=True)
        self.pending.write_text(neon.identity_dsn(endpoint, server.password, "system"), encoding="utf-8")
        rows, output = self.rotate(server, ask=lambda _p: self.fail("no debe pedir la temporal"))
        self.assertEqual(rows[0][1], "OK")
        self.assertIn("MCP_IDENTITY_DSN=", self.env.read_text(encoding="utf-8"))
        self.assertFalse(self.pending.exists())
        self.assertNotIn(server.password, output)

    def test_unapplied_pending_rotation_is_discarded(self):
        _, endpoint, _, _ = neon.readonly_credentials(self.env)
        self.pending.parent.mkdir(parents=True)
        self.pending.write_text(neon.identity_dsn(endpoint, "NuncaAplicada-ZxC987vbn654", "system"), encoding="utf-8")
        rows, _ = self.rotate(FakeServer(TEMP))
        self.assertEqual(rows[0][1], "INFO")
        self.assertEqual([s for _, s, _ in rows[1:]], ["OK"] * (len(rows) - 1))
        self.assertFalse(self.pending.exists())

    def test_temporary_still_valid_after_retries_is_a_failure(self):
        rows, _ = self.rotate(FakeServer(TEMP, keep_old=True))
        self.assertIn(("La contraseña temporal ya no conecta", "FALLO"), [(n, s) for n, s, _ in rows])

    def test_successful_rotation_uses_explicit_write_transaction(self):
        server = FakeServer(TEMP)
        rows, output = self.rotate(server)
        self.assertEqual([status for _, status, _ in rows], ["OK"] * len(rows))
        self.assertFalse(self.pending.exists())  # archivo de recuperación eliminado al guardar en .env
        start = server.statements.index("BEGIN READ WRITE")
        self.assertEqual(server.statements[start - 1:start + 3],
                         ["SELECT current_user", "BEGIN READ WRITE", "ALTER ROLE CURRENT_USER PASSWORD <literal>", "COMMIT"])
        new_password = server.password
        self.assertNotEqual(new_password, TEMP)
        self.assertTrue(neon.password_ok(new_password))
        env_text = self.env.read_text(encoding="utf-8")
        self.assertIn("MCP_IDENTITY_DSN=postgresql://mcp_identity_ro:", env_text)
        self.assertIn("sslmode=verify-full", env_text)
        self.assertNotIn(TEMP, env_text)
        for secret in (TEMP, new_password, "ro-secreto-simulado"):
            self.assertNotIn(secret, output)

    def test_rejected_rotation_keeps_temporary_and_writes_nothing(self):
        server = FakeServer(TEMP, reject_alter=True)
        rows, output = self.rotate(server)
        self.assertIn(("Autorrotación (ALTER ROLE CURRENT_USER)", "FALLO"), [(n, s) for n, s, _ in rows])
        self.assertIn("42501", rows[-1][2])
        self.assertIn("ROLLBACK", server.statements)
        self.assertNotIn("COMMIT", server.statements)
        self.assertEqual(server.password, TEMP)
        self.assertNotIn("MCP_IDENTITY_DSN", self.env.read_text(encoding="utf-8"))
        self.assertFalse(self.pending.exists())
        self.assertNotIn(TEMP, output)

    def test_refuses_unignored_env_or_existing_dsn(self):
        with self.assertRaises(neon.Fallo):
            self.rotate(FakeServer(TEMP), ignored=False)
        self.env.write_text(self.env.read_text(encoding="utf-8") + "MCP_IDENTITY_DSN=postgresql://x@h/d\n", encoding="utf-8")
        with self.assertRaises(neon.Fallo):
            self.rotate(FakeServer(TEMP))

    def test_contingency_stores_definitive_without_printing_it(self):
        server = FakeServer("DefinitivaSimulada-XyZ987abc654")
        out = io.StringIO()
        with redirect_stdout(out):
            rows = neon.contingencia(connect=server.connect, ask=lambda _p: server.password, env_file=self.env,
                                     ignored=lambda _p: True, choose_root=lambda attempt: (attempt("system"), "system")[1])
            neon.print_rows("contingencia", rows)
        self.assertEqual([s for _, s, _ in rows], ["OK", "OK", "OK"])  # conecta, guarda y el DSN guardado conecta
        self.assertIn("MCP_IDENTITY_DSN=", self.env.read_text(encoding="utf-8"))
        self.assertNotIn(server.password, out.getvalue())

    def test_tls_root_fallback(self):
        tried = []

        def attempt(root):
            tried.append(root)
            if root == "system":
                raise psycopg.OperationalError("certificate verify failed")

        self.assertEqual(neon.choose_sslrootcert(attempt, fallback=lambda: "C:\\local\\raices.pem"), "C:\\local\\raices.pem")
        self.assertEqual(tried, ["system", "C:\\local\\raices.pem"])

    def test_temporal_prints_ready_line_once(self):
        out = io.StringIO()
        with redirect_stdout(out):
            neon.temporal()
        line = [l for l in out.getvalue().splitlines() if "v_temporal text := '" in l]
        self.assertEqual(len(line), 1)
        self.assertTrue(neon.password_ok(re.search(r"'(.*)'", line[0]).group(1)))


class FingerprintTests(GuardedTestCase):
    def test_new_view_and_role_are_excluded(self):
        before = {"rel:public.app_user:r": ["neondb_owner=arwdDxtm/neondb_owner", "xiyansql_readonly=r/neondb_owner"]}
        after_items = [
            ("rel", "public.app_user:r", ["neondb_owner=arwdDxtm/neondb_owner", "xiyansql_readonly=r/neondb_owner"]),
            ("rel", "public.mcp_identity_v:v", ["mcp_identity_ro=r/neondb_owner"]),
            ("col", "public.mcp_identity_v.user_id", ["x=r/y"]),
            ("nsp", "public", ["neondb_owner=UC/neondb_owner", "mcp_identity_ro=U/neondb_owner"]),
            ("rol", "mcp_identity_ro", ["false"]),
            ("miembro", "mcp_identity_ro>neondb_owner", ["neondb_owner", "true"]),
        ]
        after = {}
        for kind, key, values in after_items:
            kept = neon.filter_preexisting(kind, key, values)
            if kept:
                after[kept[0]] = kept[1]
        before["nsp:public"] = ["neondb_owner=UC/neondb_owner"]
        self.assertEqual(neon.fingerprint_diff(before, after), [])

    def test_other_changes_are_detected(self):
        before = {"rel:public.app_user:r": ["neondb_owner=arwdDxtm/neondb_owner"]}
        changed = {"rel:public.app_user:r": ["neondb_owner=arwdDxtm/neondb_owner", "otro=r/neondb_owner"]}
        self.assertEqual(neon.fingerprint_diff(before, changed), ["rel:public.app_user:r"])
        self.assertEqual(neon.fingerprint_diff(before, {}), ["rel:public.app_user:r"])


class ScriptedDb:
    """Base simulada para ``verificar``: respuestas por fragmento de consulta."""

    def __init__(self, answers: dict[str, object], tls: bool = True):
        self.answers, self.tls = answers, tls

    def connect(self, conninfo: str = "", **kwargs):
        db = self

        class Cursor:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def execute(self, query, params=None):
                for fragment, answer in db.answers.items():
                    if fragment in query:
                        if isinstance(answer, Exception):
                            raise answer
                        self.answer = answer
                        return self
                raise AssertionError(f"consulta no prevista: {query[:60]}")

            def fetchone(self):
                return self.answer

            def fetchall(self):
                return self.answer

        class Connection:
            read_only = False
            pgconn = type("PGconn", (), {"ssl_in_use": db.tls})()

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def cursor(self):
                return Cursor()

            def rollback(self):
                pass

        return Connection()


class VerifyTests(GuardedTestCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name)
        self.env, self.operator, self.fp = base / ".env", base / ".env.mcp", base / "huella.json"
        self.env.write_text(f"DATABASE_URL_READONLY={RO_DSN}\nMCP_IDENTITY_DSN=postgresql://mcp_identity_ro:x@"
                            "ep-prueba-123.us-east-2.aws.neon.tech:5432/neondb?sslmode=verify-full&sslrootcert=system"
                            "&channel_binding=require\n", encoding="utf-8")
        self.operator.write_text("MCP_OAUTH_ISSUER=https://pruebas.authkit.app\nMCP_OAUTH_RESOURCE=http://localhost:8100/mcp\n"
                                 "MCP_IDENTITY_MAP=user_01PRUEBA=1\n", encoding="utf-8")
        self.fp.write_text(json.dumps({"huella": {}, "legibles_modelo_r": [35, 39]}), encoding="utf-8")

    def answers(self, **overrides):
        denied = psycopg.errors.InsufficientPrivilege("permission denied")
        values = {
            "SELECT current_user": ("mcp_identity_ro",),
            "SHOW transaction_read_only": ("on",),
            "FROM public.mcp_identity_v": (1, True),
            "FROM public.app_user": denied, "FROM public.role ": denied, "FROM public.role LIMIT": denied,
            "FROM public.permission": denied, "FROM public.role_permission": denied,
            "has_any_column_privilege": (0, 0, False, 0, 0, False),
        }
        values.update(overrides)
        return values

    def run_verify(self, db: ScriptedDb, readonly: ScriptedDb):
        def connect(conninfo="", **kwargs):
            return (readonly if "ro_user" in conninfo else db).connect(conninfo, **kwargs)

        def identity_connect(_dsn):
            class Cur:
                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    return False

                def execute(self, *_a):
                    pass

                def fetchall(self):
                    return [(True, False, "ADMIN", True, True, [])]

            class Conn:
                def cursor(self):
                    return Cur()

                def close(self):
                    pass

            return Conn

        return neon.verificar(connect=connect, env_file=self.env, fingerprint_file=self.fp, environ={},
                              operator_dotenv=self.operator, identity_connect=identity_connect)

    def readonly_db(self, readable=(35, 39)):
        empty = {kind: [] for kind in neon.FINGERPRINT_QUERIES}
        answers = {query[:40]: [] for query in neon.FINGERPRINT_QUERIES.values()}
        answers["SELECT count(*) FILTER"] = readable
        del empty
        return ScriptedDb(answers)

    def test_all_ok_when_role_is_minimal(self):
        rows = self.run_verify(ScriptedDb(self.answers()), self.readonly_db())
        self.assertEqual([r for r in rows if r[1] == "FALLO"], [])
        self.assertIn("Usuario piloto 1 resuelto por el MCP (vista)", [r[0] for r in rows])

    def test_unexpected_privileges_are_reported(self):
        cases = {
            "lee app_user": self.answers(**{"FROM public.app_user": (1,)}),
            "otros objetos legibles": self.answers(has_any_column_privilege=(3, 0, False, 0, 0, False)),
            "escritura": self.answers(has_any_column_privilege=(0, 2, False, 0, 0, False)),
            "crea objetos": self.answers(has_any_column_privilege=(0, 0, True, 0, 0, False)),
            "otro rol": self.answers(**{"SELECT current_user": ("xiyansql_readonly",)}),
        }
        for name, answers in cases.items():
            with self.subTest(name):
                rows = self.run_verify(ScriptedDb(answers), self.readonly_db())
                self.assertTrue(any(status == "FALLO" for _, status, _ in rows))
        rows = self.run_verify(ScriptedDb(self.answers(), tls=False), self.readonly_db())
        self.assertIn(("Conectado como mcp_identity_ro con TLS verificado", "FALLO"), [(n, s) for n, s, _ in rows])

    def test_changed_scope_of_existing_credential_is_reported(self):
        rows = self.run_verify(ScriptedDb(self.answers()), self.readonly_db(readable=(36, 39)))
        self.assertIn(("Credencial de Modelo R sin cambios de alcance", "FALLO"), [(n, s) for n, s, _ in rows])
