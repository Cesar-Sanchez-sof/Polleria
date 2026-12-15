import { randomUUID } from "node:crypto";
import { agentsConnection } from "@/lib/ai-assistant/config";
import { IDENTITY_HEADER, signIdentity } from "@/lib/ai-assistant/identity";
import type { SessionPayload } from "@/lib/auth/session";
import {
  ConflictError,
  DomainError,
  ForbiddenError,
  NotFoundError,
  UnauthorizedError,
  ValidationError,
} from "@/lib/http/errors";

const TOKEN_HEADER = "X-Internal-Token";
const IDENTITY_KEY_PATTERN = /^[0-9a-f]{64,}$/i;
const RUN_ID_PATTERN = /^[0-9a-f]{32}$/;
const REQUEST_TIMEOUT_MS = 10_000;
const START_TIMEOUT_MS = 55_000;

export interface AgentEvaluationRun {
  runId: string;
  status: "running" | "completed" | "failed" | "cancelled";
  output: string;
  exitCode: number | null;
  startedAt: string;
  finishedAt: string | null;
}

function isAgentEvaluationRun(value: unknown): value is AgentEvaluationRun {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return false;
  const run = value as Record<string, unknown>;
  return (
    typeof run.runId === "string" &&
    RUN_ID_PATTERN.test(run.runId) &&
    ["running", "completed", "failed", "cancelled"].includes(String(run.status)) &&
    typeof run.output === "string" &&
    (typeof run.exitCode === "number" || run.exitCode === null) &&
    typeof run.startedAt === "string" &&
    (typeof run.finishedAt === "string" || run.finishedAt === null)
  );
}

function errorMessage(value: unknown): string | null {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return null;
  const error = (value as Record<string, unknown>).error;
  return typeof error === "string" && error.trim() ? error : null;
}

async function requestEvaluationService(
  session: SessionPayload,
  path: string,
  payload: Record<string, unknown>,
): Promise<AgentEvaluationRun> {
  const connection = agentsConnection(process.env, "demo");
  if (!connection) {
    throw new DomainError("El servicio de evaluación de agentes no está configurado.", 503);
  }

  const identityKey = process.env.AI_ASSISTANT_IDENTITY_KEY?.trim() ?? "";
  if (
    !IDENTITY_KEY_PATTERN.test(identityKey) ||
    connection.token.toLowerCase() === identityKey.toLowerCase()
  ) {
    throw new DomainError(
      "La identidad del servicio de evaluación no está configurada correctamente.",
      503,
    );
  }

  const traceId = randomUUID().replaceAll("-", "");
  const body = JSON.stringify({
    id_traza: traceId,
    usuario: { id: session.userId, rol: session.role },
    ...payload,
  });

  let response: Response;
  try {
    response = await fetch(`${connection.serviceUrl}/v1/evaluations/${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        [TOKEN_HEADER]: connection.token,
        [IDENTITY_HEADER]: await signIdentity(
          identityKey,
          { userId: session.userId, rol: session.role, traceId },
          new Date(),
        ),
      },
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(path === "start" ? START_TIMEOUT_MS : REQUEST_TIMEOUT_MS),
    });
  } catch (error) {
    if (path === "start" && error instanceof Error && error.name === "TimeoutError") {
      throw new DomainError(
        "El servicio tardó en responder; espera unos segundos y vuelve a intentar.",
        503,
      );
    }
    throw new DomainError("No se pudo conectar con el servicio de evaluación de agentes.", 503);
  }

  let responseBody: unknown;
  try {
    responseBody = await response.json();
  } catch {
    throw new DomainError("El servicio de evaluación devolvió una respuesta inválida.", 502);
  }

  if (!response.ok) {
    const message = errorMessage(responseBody) ?? "El servicio de evaluación rechazó la solicitud.";
    if (response.status === 400) throw new ValidationError(message);
    if (response.status === 401) throw new UnauthorizedError(message);
    if (response.status === 403) throw new ForbiddenError(message);
    if (response.status === 404) throw new NotFoundError(message);
    if (response.status === 409) throw new ConflictError(message);
    throw new DomainError(message, response.status >= 500 ? 503 : 502);
  }

  if (!isAgentEvaluationRun(responseBody)) {
    throw new DomainError("El servicio de evaluación devolvió datos de ejecución inválidos.", 502);
  }
  return responseBody;
}

export function startAgentEvaluation(
  session: SessionPayload,
  command: string,
): Promise<AgentEvaluationRun> {
  return requestEvaluationService(session, "start", { command });
}

export function getAgentEvaluation(
  session: SessionPayload,
  runId: string,
): Promise<AgentEvaluationRun> {
  if (!RUN_ID_PATTERN.test(runId))
    throw new ValidationError("El identificador de ejecución no es válido.");
  return requestEvaluationService(session, "status", { run_id: runId });
}

export function cancelAgentEvaluation(
  session: SessionPayload,
  runId: string,
): Promise<AgentEvaluationRun> {
  if (!RUN_ID_PATTERN.test(runId))
    throw new ValidationError("El identificador de ejecución no es válido.");
  return requestEvaluationService(session, "cancel", { run_id: runId });
}
