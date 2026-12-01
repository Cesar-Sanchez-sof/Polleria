"""Resolución documentada de los conflictos con origin/develop (solo en el worktree temporal)."""
import re
import shutil
import sys
from pathlib import Path

wt = Path(sys.argv[1])
pat = re.compile(r"<<<<<<< nuestro\n(.*?)=======\n(.*?)>>>>>>> develop\n", re.S)


def resolve(path, chooser):
    p = wt / path
    t = p.read_text(encoding="utf-8")
    hunks = pat.findall(t)
    assert len(hunks) == 1, (path, len(hunks))
    t = pat.sub(lambda m: chooser(m.group(1), m.group(2)), t)
    p.write_text(t, encoding="utf-8", newline="\n")


# settings.py: develop retiró las claves de Gemini/Groq (agentes en agents-service); se conserva la línea del canal MCP.
resolve("ai-service/src/ai_service/config/settings.py",
        lambda ours, dev: "        MCP_TOKEN_VAR, MCP_IDENTITY_KEY_VAR, MCP_USERS_VAR,  # canal MCP (opcional)\n")
# routes.py: versión de develop (sin la ruta de agentes); los cambios del canal proxy/mcp se fusionan solos.
resolve("ai-service/src/ai_service/http/routes.py", lambda ours, dev: dev)
# AssistantWidget.tsx: versión de develop (diagnosticRouteLabel) + etiqueta de la ruta métrica.
resolve("components/ai-assistant/AssistantWidget.tsx", lambda ours, dev: dev)
w = wt / "components/ai-assistant/AssistantWidget.tsx"
t = w.read_text(encoding="utf-8")
a = '  if (route === "ampliada") return "ampliada (fuera del catálogo entrenado)";\n'
assert t.count(a) == 1
t = t.replace(a, '  if (route === "metrica") return "métrica contable (plantilla verificada, cálculo determinista)";\n' + a)
w.write_text(t, encoding="utf-8", newline="\n")
# test_mcp_channel.py: create_app sin agentes; la ruta de agentes ya no existe en ai-service (404).
m = wt / "ai-service/tests/test_mcp_channel.py"
t = m.read_text(encoding="utf-8")
t = t.replace("        app = create_app(self.settings, self.spy, agent=self.agent)\n",
              "        app = create_app(self.settings, self.spy)  # develop: los agentes Gemini/Groq viven en agents-service\n")
t = t.replace('''        response = self.mcp(path="/v1/agent/queries")
        self.assertEqual(response.status_code, 401)''', '''        # En develop los agentes se trasladaron a agents-service: ai-service ya no expone /v1/agent/queries.
        response = self.mcp(path="/v1/agent/queries")
        self.assertEqual(response.status_code, 404)''')
m.write_text(t, encoding="utf-8", newline="\n")
# Prueba nueva del contrato: en develop las pruebas del asistente viven en test/unit/ai-assistant/.
src = wt / "lib/ai-assistant/contract-final.test.ts"
dst = wt / "test/unit/ai-assistant/contract-final.test.ts"
shutil.move(str(src), str(dst))
print("resuelto")
