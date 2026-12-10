"use client";

import { AlertCircle, CircleStop, Play, ShieldCheck, Terminal } from "lucide-react";
import {
  type KeyboardEvent,
  SyntheticEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { usePermissions } from "@/components/personalized/PermissionsProvider";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { Button } from "@/components/ui/button";

type RunStatus = "running" | "completed" | "failed" | "cancelled";

interface EvaluationRun {
  runId: string;
  status: RunStatus;
  output: string;
  exitCode: number | null;
  startedAt: string;
  finishedAt: string | null;
}

function isEvaluationRun(value: unknown): value is EvaluationRun {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return false;
  const run = value as Record<string, unknown>;
  return (
    typeof run.runId === "string" &&
    /^[0-9a-f]{32}$/.test(run.runId) &&
    ["running", "completed", "failed", "cancelled"].includes(String(run.status)) &&
    typeof run.output === "string" &&
    (typeof run.exitCode === "number" || run.exitCode === null) &&
    typeof run.startedAt === "string" &&
    (typeof run.finishedAt === "string" || run.finishedAt === null)
  );
}

async function readRun(response: Response): Promise<EvaluationRun> {
  let value: unknown;
  try {
    value = await response.json();
  } catch {
    throw new Error("El servidor devolvió una respuesta inválida.");
  }
  if (!response.ok) {
    const message =
      typeof value === "object" &&
      value !== null &&
      "error" in value &&
      typeof value.error === "string"
        ? value.error
        : "No se pudo completar la solicitud.";
    throw new Error(message);
  }
  if (!isEvaluationRun(value))
    throw new Error("El servidor devolvió datos de ejecución inválidos.");
  return value;
}

const INITIAL_OUTPUT = [
  "Consola de evaluación de agentes",
  "Solo se ejecuta el evaluador Text-to-SQL permitido; no se admiten comandos del sistema.",
  "Ejemplo: python -m test.agents.text-to-sql.evaluate_agents --provider gemini --report-number 1 --start-at 1 --limit 10",
  "",
].join("\n");

const STATUS_LABELS: Record<RunStatus, string> = {
  running: "en curso",
  completed: "completada",
  failed: "fallida",
  cancelled: "cancelada",
};

export default function AgentEvaluationPage() {
  const { can } = usePermissions();
  const [command, setCommand] = useState("");
  const [run, setRun] = useState<EvaluationRun | null>(null);
  const [output, setOutput] = useState(INITIAL_OUTPUT);
  const [starting, setStarting] = useState(false);
  const [requestError, setRequestError] = useState<string | null>(null);
  const terminalRef = useRef<HTMLPreElement>(null);
  const seenRunOutput = useRef("");

  const appendRunOutput = useCallback((nextOutput: string) => {
    const previous = seenRunOutput.current;
    if (nextOutput.startsWith(previous)) {
      const newText = nextOutput.slice(previous.length);
      if (newText) setOutput((current) => current + newText);
    } else {
      setOutput(
        (current) =>
          `${current}\n[La salida anterior fue recortada por el servicio]\n${nextOutput}`,
      );
    }
    seenRunOutput.current = nextOutput;
  }, []);

  useEffect(() => {
    terminalRef.current?.scrollTo({ top: terminalRef.current.scrollHeight });
  }, [output]);

  useEffect(() => {
    if (run?.status !== "running") return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;

    const poll = async () => {
      try {
        const response = await fetch(
          `/api/agents/evaluations?id=${encodeURIComponent(run.runId)}`,
          {
            cache: "no-store",
          },
        );
        const updated = await readRun(response);
        if (!active) return;
        setRun(updated);
        appendRunOutput(updated.output);
        setRequestError(null);
        if (updated.status === "running") timer = setTimeout(poll, 1200);
      } catch (error) {
        if (!active) return;
        setRequestError(
          error instanceof Error ? error.message : "No se pudo consultar la ejecución.",
        );
        timer = setTimeout(poll, 3000);
      }
    };

    timer = setTimeout(poll, 700);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [appendRunOutput, run?.runId, run?.status]);

  async function startEvaluation(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = command.trim();
    if (!input || starting || run?.status === "running") return;

    setStarting(true);
    setRequestError(null);
    setOutput((current) => `${current}$ ${input}\n`);
    setCommand("");
    seenRunOutput.current = "";
    try {
      const response = await fetch("/api/agents/evaluations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: input }),
      });
      const started = await readRun(response);
      setRun(started);
      appendRunOutput(started.output);
    } catch (error) {
      const message = error instanceof Error ? error.message : "No se pudo iniciar la evaluación.";
      setOutput((current) => `${current}Error: ${message}\n`);
      setRequestError(message);
    } finally {
      setStarting(false);
    }
  }

  async function cancelEvaluation() {
    if (run?.status !== "running") return;
    setRequestError(null);
    try {
      const response = await fetch(`/api/agents/evaluations?id=${encodeURIComponent(run.runId)}`, {
        method: "DELETE",
      });
      const updated = await readRun(response);
      setRun(updated);
      appendRunOutput(updated.output);
    } catch (error) {
      setRequestError(error instanceof Error ? error.message : "No se pudo detener la evaluación.");
    }
  }

  function handleCommandKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  const running = run?.status === "running";
  const canStart = can("evaluaciones.crear");
  const canCancel = can("evaluaciones.editar");

  return (
    <div className="min-h-full bg-muted/30">
      <ModuleHeader
        title="Evaluación de agentes"
        subtitle="Consola segura para ejecutar pruebas Text-to-SQL"
        icon={Terminal}
        iconClassName="bg-slate-900 text-emerald-300"
      />

      <main className="mx-auto flex w-full max-w-6xl flex-col gap-5 p-4 sm:p-6">
        <section className="rounded-xl border border-border bg-card p-4 shadow-sm sm:p-5">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700" />
            <div className="min-w-0">
              <h2 className="font-semibold text-foreground">Comandos permitidos</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                La consola solo acepta el evaluador de agentes; no ejecuta PowerShell, Python
                arbitrario ni otros programas. La misma validación se aplica localmente y en el
                servicio desplegado.
              </p>
              <code className="mt-3 block overflow-x-auto rounded-lg bg-muted px-3 py-2 font-mono text-xs text-foreground">
                python -m test.agents.text-to-sql.evaluate_agents --provider gemini --report-number
                1 --start-at 1 --limit 10
              </code>
              <p className="mt-2 text-xs text-muted-foreground">
                El número de reporte es obligatorio. También puedes usar{" "}
                <code>--provider all|gemini|groq</code>,<code> --cases 1 4 7</code>, o el rango con{" "}
                <code>--start-at</code> y <code>--limit</code>.
              </p>
            </div>
          </div>
        </section>

        <section className="overflow-hidden rounded-xl border border-slate-800 bg-slate-950 shadow-lg">
          <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
            <div className="flex items-center gap-2">
              <span
                className={`h-2.5 w-2.5 rounded-full ${running ? "animate-pulse bg-amber-400" : "bg-emerald-400"}`}
              />
              <span className="font-mono text-xs text-slate-300">
                {running
                  ? "evaluación en curso"
                  : run
                    ? `estado: ${STATUS_LABELS[run.status]}`
                    : "terminal lista"}
              </span>
            </div>
            {running && canCancel ? (
              <Button
                type="button"
                variant="destructive"
                size="sm"
                onClick={() => void cancelEvaluation()}
              >
                <CircleStop className="mr-1.5 h-4 w-4" />
                Detener
              </Button>
            ) : null}
          </div>

          <pre
            ref={terminalRef}
            aria-label="Salida de la evaluación"
            aria-live="polite"
            className="h-[calc(55vh-20px)] max-h-126.25 min-h-64 overflow-auto whitespace-pre-wrap break-words p-4 font-mono text-xs leading-5 text-emerald-100 sm:text-sm"
          >
            {output}
          </pre>

          <form onSubmit={startEvaluation} className="border-t border-slate-800 p-3 sm:p-4">
            <label htmlFor="evaluation-command" className="sr-only">
              Comando de evaluación
            </label>
            <div className="flex flex-col gap-2 sm:flex-row">
              <textarea
                id="evaluation-command"
                value={command}
                onChange={(event) => setCommand(event.target.value)}
                onKeyDown={handleCommandKeyDown}
                placeholder="Escribe el comando permitido…"
                rows={2}
                maxLength={1000}
                disabled={running || starting}
                className="min-h-11 flex-1 resize-y rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-slate-100 outline-none placeholder:text-slate-500 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20 disabled:opacity-60"
              />
              <Button
                type="submit"
                disabled={!canStart || !command.trim() || running || starting}
                className="h-11 shrink-0 gap-2 sm:self-end"
              >
                <Play className="h-4 w-4" />
                {starting ? "Iniciando…" : "Ejecutar"}
              </Button>
            </div>
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
              <span>Enter para ejecutar · Shift+Enter para nueva línea</span>
              {!canStart ? <span>Tu rol no tiene permiso para iniciar evaluaciones.</span> : null}
            </div>
          </form>
        </section>

        {requestError ? (
          <p
            role="alert"
            className="flex items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            {requestError}
          </p>
        ) : null}
        {run && run.status !== "running" ? (
          <p className="text-right text-xs text-muted-foreground">
            {run.finishedAt ? `Finalizó: ${new Date(run.finishedAt).toLocaleString()}` : null}
            {run.exitCode !== null ? ` · código de salida ${run.exitCode}` : null}
          </p>
        ) : null}
      </main>
    </div>
  );
}
