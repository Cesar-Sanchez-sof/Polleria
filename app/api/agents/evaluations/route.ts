import { NextResponse } from "next/server";
import type { SessionPayload } from "@/lib/auth/session";
import { createApiHandler, UnauthorizedError, ValidationError } from "@/lib/http/route-handler";
import {
  cancelAgentEvaluation,
  getAgentEvaluation,
  startAgentEvaluation,
} from "@/lib/services/integrations/agent-evaluation.service";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

interface StartEvaluationBody {
  command: string;
}

function parseStartBody(raw: unknown): StartEvaluationBody {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) {
    throw new ValidationError("El comando de evaluación es obligatorio.");
  }
  const input = raw as Record<string, unknown>;
  if (Object.keys(input).some((key) => key !== "command")) {
    throw new ValidationError("La solicitud contiene campos no permitidos.");
  }
  if (typeof input.command !== "string" || !input.command.trim() || input.command.length > 1000) {
    throw new ValidationError("El comando debe ser texto y no superar 1000 caracteres.");
  }
  return { command: input.command.trim() };
}

function requireSession(session: SessionPayload | undefined): SessionPayload {
  if (!session) throw new UnauthorizedError();
  return session;
}

function readRunId(searchParams: URLSearchParams): string {
  const runId = searchParams.get("id")?.trim() ?? "";
  if (!/^[0-9a-f]{32}$/.test(runId)) {
    throw new ValidationError("El identificador de ejecución no es válido.");
  }
  return runId;
}

export const POST = createApiHandler<StartEvaluationBody>({
  permission: "evaluaciones.crear",
  schema: parseStartBody,
  handler: async ({ body, session }) =>
    NextResponse.json(await startAgentEvaluation(requireSession(session), body.command), {
      headers: { "Cache-Control": "no-store" },
    }),
});

export const GET = createApiHandler({
  permission: "evaluaciones.ver",
  handler: async ({ searchParams, session }) =>
    NextResponse.json(await getAgentEvaluation(requireSession(session), readRunId(searchParams)), {
      headers: { "Cache-Control": "no-store" },
    }),
});

export const DELETE = createApiHandler({
  permission: "evaluaciones.editar",
  handler: async ({ searchParams, session }) =>
    NextResponse.json(
      await cancelAgentEvaluation(requireSession(session), readRunId(searchParams)),
      {
        headers: { "Cache-Control": "no-store" },
      },
    ),
});
