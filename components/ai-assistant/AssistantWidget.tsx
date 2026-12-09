"use client";

import {
  AlertCircle,
  Check,
  ChevronDown,
  CircleHelp,
  Info,
  Maximize2,
  MessageCircle,
  Minimize2,
  Minus,
  SendHorizontal,
  Sparkles,
  X,
} from "lucide-react";
import { usePathname } from "next/navigation";
/**
 * Asistente financiero flotante (SPEC-023). Se monta una sola vez en el layout raíz para conservar
 * la conversación mientras se navega por el ERP. No bloquea la interfaz: es un panel fijo, no modal.
 *
 * Solo habla con `/api/assistant` (proxy del servidor); nunca recibe claves, tokens ni roles.
 */
import { type Ref, useCallback, useEffect, useReducer, useRef, useState } from "react";
import {
  type ChatMessage,
  conversationReducer,
  historyForRequest,
  initialConversation,
  userKeyFrom,
} from "@/components/ai-assistant/conversation-state";
import { VoiceButton } from "@/components/ai-assistant/VoiceButton";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuShortcut,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { type AgentTable, type Diagnostic, MAX_MESSAGE_CHARS } from "@/lib/ai-assistant/contract";
import {
  ASSISTANT_MODELS,
  type AssistantModelId,
  DEFAULT_MODEL,
  isModelId,
  MODEL_INFO,
  type ModelInfo,
} from "@/lib/ai-assistant/models";
import type { ReplyDetail } from "@/lib/ai-assistant/presentation";
import { cn } from "@/lib/utils";

const SLOW_QUERY_MS = 20_000;
const NO_MODELS_MESSAGE = "No hay modelos disponibles por el momento.";
const CONNECTION_ERROR =
  "No pude comunicarme con el asistente. Revisa tu conexión e inténtalo de nuevo.";

type Status = {
  enabled: boolean;
  fakeData?: boolean;
  usuario?: number;
  suggestions?: string[];
  modelos?: ModelInfo[];
  /** Los tres modelos del selector, con su disponibilidad en este servidor. */
  catalogo?: (ModelInfo & { disponible: boolean })[];
  modeloPredeterminado?: string;
  /** Dictado por voz habilitado en este servidor (interruptor `assistant.voice`). */
  dictado?: boolean;
};

function newId(): string {
  return crypto.randomUUID();
}

function diagnosticStageKey(stage: Diagnostic["etapas"][number], occurrence: number): string {
  return [stage.etapa, stage.estado, stage.codigo ?? "", stage.ms, occurrence].join(":");
}

function reportNameForPath(pathname: string | null): string {
  if (pathname?.includes("trial-balance")) return "el Balance de Comprobación";
  if (pathname?.includes("balance")) return "el Balance General";
  if (pathname?.includes("income-statement")) return "el Estado de Resultados";
  if (pathname?.includes("executive-summary")) return "el Resumen Ejecutivo";
  if (pathname?.includes("cash-flow")) return "el Flujo de Efectivo";
  if (pathname?.includes("dashboard")) return "el Dashboard Contable";
  return "este reporte contable";
}

function dictationWithSeparator(previous: string, text: string): string {
  const prefix = previous.trim().length > 0 ? previous.trimEnd() + " " : "";
  return (prefix + text).slice(0, MAX_MESSAGE_CHARS);
}

function executionAccuracyLabel(info: ModelInfo): string {
  const accuracy = info.executionAccuracy;
  if (!accuracy) return "sin evaluación registrada";
  const rate = `${(accuracy.rate * 100).toFixed(2)}% (${accuracy.correct}/${accuracy.total})`;
  if (!accuracy.generatedAt) return rate;
  const generatedDate = new Date(accuracy.generatedAt).toLocaleDateString("es-PE");
  return `${rate} · ${generatedDate}`;
}

function diagnosticRouteLabel(route: NonNullable<Diagnostic["ruta"]>): string {
  if (route === "metrica") return "métrica contable (plantilla verificada, cálculo determinista)";
  if (route === "ampliada") return "ampliada (fuera del catálogo entrenado)";
  if (route === "entrenada") return "familia entrenada";
  return "saldo de cuenta";
}

function diagnosticQueryLabel(trace: Diagnostic): string {
  if (trace.consulta) return trace.consulta;
  if (trace.cuenta) return `saldo de la cuenta ${trace.cuenta}`;
  return "—";
}

function AssistantModeBadge({
  noModels,
  isAgent,
  fakeData,
  agentName,
}: Readonly<{ noModels: boolean; isAgent: boolean; fakeData?: boolean; agentName: string }>) {
  if (noModels) return null;
  if (isAgent) {
    return (
      <Badge
        variant="outline"
        className="mt-1 border-sky-500/50 text-xs text-sky-700 dark:text-sky-400"
        title={`${agentName} solo ve la estructura de las tablas; la base se consulta con un rol de solo lectura`}
      >
        Datos del ERP · solo lectura
      </Badge>
    );
  }
  if (fakeData) {
    return (
      <Badge
        variant="outline"
        className="mt-1 border-amber-500/50 text-xs text-amber-700 dark:text-amber-400"
      >
        Datos ficticios
      </Badge>
    );
  }
  return (
    <Badge
      variant="outline"
      className="mt-1 border-sky-500/50 text-xs text-sky-700 dark:text-sky-400"
      title="Prueba local controlada con datos reales del ERP"
    >
      Datos reales (prueba)
    </Badge>
  );
}

function AssistantGreeting({
  noModels,
  isAgent,
  fakeData,
  agentName,
}: Readonly<{ noModels: boolean; isAgent: boolean; fakeData?: boolean; agentName: string }>) {
  let greeting =
    "Hola. Pregúntame por ventas, cobros, platos, compras, pagos a proveedores o cuentas contables. Algunos ejemplos:";
  if (noModels) greeting = NO_MODELS_MESSAGE;
  else if (isAgent) {
    greeting = `Hola. Soy ${agentName}. Puedo consultar los datos contables del ERP en modo solo lectura (nunca modifico nada) y te muestro el resultado en una tabla. Escribe tu pregunta, por ejemplo: «ventas por cuenta de septiembre».`;
  } else if (fakeData) {
    greeting =
      "Hola. Puedo decirte cómo se movieron tus cuentas en un mes. Escribe tu pregunta o elige una de estas:";
  }
  return <p className="rounded-lg bg-muted/60 p-3 text-sm leading-relaxed">{greeting}</p>;
}

function ModelChoiceIndicator({
  available,
  selected,
  shortcut,
}: Readonly<{ available: boolean; selected: boolean; shortcut: number }>) {
  if (!available) {
    return (
      <span className="flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full border px-1.5 py-0.5 text-[10px] text-muted-foreground">
        <Info className="size-3" aria-hidden /> No configurado
      </span>
    );
  }
  if (selected)
    return <Check className="mt-0.5 size-4 shrink-0 text-primary" aria-label="Modelo actual" />;
  return <DropdownMenuShortcut>{shortcut}</DropdownMenuShortcut>;
}

function ChatMessageRow({ message }: Readonly<{ message: ChatMessage }>) {
  if (message.rol !== "usuario") return <AssistantBubble message={message} />;
  return (
    <div className="flex justify-end">
      <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-primary px-3 py-2 text-sm text-primary-foreground">
        {message.texto}
      </div>
    </div>
  );
}

function AssistantPanelHeader({
  expanded,
  noModels,
  isAgent,
  fakeData,
  agentName,
  onToggleExpanded,
  onMinimize,
  onClose,
}: Readonly<{
  expanded: boolean;
  noModels: boolean;
  isAgent: boolean;
  fakeData?: boolean;
  agentName: string;
  onToggleExpanded: () => void;
  onMinimize: () => void;
  onClose: () => void;
}>) {
  return (
    <header
      className={cn(
        "flex items-center gap-2 border-b bg-muted/40 py-2.5",
        expanded ? "px-4 sm:px-6" : "px-3",
      )}
    >
      <span className="flex size-8 items-center justify-center rounded-full bg-primary/10 text-primary">
        <Sparkles className="size-4" aria-hidden />
      </span>
      <div className="min-w-0 flex-1">
        <h2 className="truncate text-sm font-semibold leading-tight">Asistente financiero</h2>
        <AssistantModeBadge
          noModels={noModels}
          isAgent={isAgent}
          fakeData={fakeData}
          agentName={agentName}
        />
      </div>
      <Button
        variant="ghost"
        size="icon-sm"
        aria-label={expanded ? "Salir de pantalla completa" : "Ver en grande"}
        title={expanded ? "Salir de pantalla completa (Esc)" : "Ver en grande"}
        onClick={onToggleExpanded}
      >
        {expanded ? <Minimize2 /> : <Maximize2 />}
      </Button>
      <Button
        variant="ghost"
        size="icon-sm"
        aria-label="Minimizar asistente"
        title="Minimizar"
        onClick={onMinimize}
      >
        <Minus />
      </Button>
      <Button
        variant="ghost"
        size="icon-sm"
        aria-label="Cerrar asistente y borrar la conversación"
        title="Cerrar y borrar la conversación"
        onClick={onClose}
      >
        <X />
      </Button>
    </header>
  );
}

function AssistantMessages({
  messages,
  pending,
  slow,
  suggestions,
  noModels,
  isAgent,
  fakeData,
  agentName,
  expanded,
  onAsk,
}: Readonly<{
  messages: readonly ChatMessage[];
  pending: boolean;
  slow: boolean;
  suggestions: readonly string[];
  noModels: boolean;
  isAgent: boolean;
  fakeData?: boolean;
  agentName: string;
  expanded: boolean;
  onAsk: (text: string) => void;
}>) {
  return (
    <>
      {messages.length === 0 && (
        <div className="space-y-3 py-2">
          <AssistantGreeting
            noModels={noModels}
            isAgent={isAgent}
            fakeData={fakeData}
            agentName={agentName}
          />
          <div className="flex flex-col gap-2">
            {suggestions.map((suggestion) => (
              <Button
                key={suggestion}
                variant="outline"
                size="sm"
                className="h-auto justify-start whitespace-normal py-2 text-left text-[13px]"
                onClick={() => onAsk(suggestion)}
              >
                {suggestion}
              </Button>
            ))}
          </div>
        </div>
      )}
      {messages.map((message) => (
        <ChatMessageRow key={message.id} message={message} />
      ))}
      {pending && (
        <output
          className="flex items-center gap-2 text-sm text-muted-foreground"
          aria-live="polite"
        >
          <Spinner className="size-4" />
          <span>
            {slow
              ? "Esto está tardando un poco más de lo habitual. Sigo consultando…"
              : "Consultando…"}
          </span>
        </output>
      )}
      <span className="sr-only">{expanded ? "Asistente expandido" : "Asistente en ventana"}</span>
    </>
  );
}

function AssistantModelSelector({
  models,
  model,
  pending,
  onChange,
}: Readonly<{
  models: readonly ModelInfo[];
  model: AssistantModelId;
  pending: boolean;
  onChange: (model: AssistantModelId) => void;
}>) {
  const current = MODEL_INFO[model];
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        disabled={pending}
        aria-label="Cambiar modelo de IA"
        className="flex h-7 items-center gap-1.5 rounded-md bg-muted px-2 text-xs font-medium hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50"
      >
        {current.nombre}
        <span className="text-muted-foreground">{current.version}</span>
        <ChevronDown className="size-3.5 text-muted-foreground" aria-hidden />
      </DropdownMenuTrigger>
      <DropdownMenuContent
        side="top"
        align="start"
        className="w-[min(20rem,calc(100vw-2rem))]"
        onKeyDown={(event) => {
          const picked = ASSISTANT_MODELS[Number(event.key) - 1];
          if (picked && models.some((item) => item.id === picked)) {
            onChange(picked);
            event.preventDefault();
          }
        }}
      >
        {ASSISTANT_MODELS.map((id, index) => {
          const info = MODEL_INFO[id];
          const available = models.some((item) => item.id === id);
          return (
            <DropdownMenuItem
              key={id}
              disabled={!available}
              onClick={() => onChange(id)}
              className="items-start"
            >
              <span className="flex min-w-0 flex-1 flex-col">
                <span className="flex items-baseline gap-1.5 whitespace-nowrap">
                  {info.nombre}
                  <span className="text-muted-foreground">{info.version}</span>
                </span>
                <span className="text-[11px] leading-snug text-muted-foreground">
                  {info.descripcion}
                </span>
                <span className="mt-1 text-[11px] leading-snug text-foreground/75">
                  EX más reciente: {executionAccuracyLabel(info)}
                </span>
              </span>
              <ModelChoiceIndicator
                available={available}
                selected={id === model}
                shortcut={index + 1}
              />
            </DropdownMenuItem>
          );
        })}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function AssistantComposer({
  inputRef,
  draft,
  pending,
  noModels,
  dictationEnabled,
  expanded,
  voiceError,
  onDraftChange,
  onText,
  onVoiceError,
  onAsk,
}: Readonly<{
  inputRef: Ref<HTMLTextAreaElement>;
  draft: string;
  pending: boolean;
  noModels: boolean;
  dictationEnabled?: boolean;
  expanded: boolean;
  voiceError: string | null;
  onDraftChange: (value: string) => void;
  onText: (text: string) => void;
  onVoiceError: (error: string | null) => void;
  onAsk: () => void;
}>) {
  return (
    <>
      {voiceError && (
        <p role="alert" className="text-xs text-destructive">
          {voiceError}
        </p>
      )}
      <div className="flex items-end gap-2">
        <Textarea
          ref={inputRef}
          value={draft}
          maxLength={MAX_MESSAGE_CHARS}
          rows={1}
          placeholder="Escribe tu pregunta…"
          aria-label="Pregunta para el asistente"
          className={cn("min-h-9 resize-none text-sm", expanded ? "max-h-48" : "max-h-28")}
          disabled={pending || noModels}
          onChange={(event) => onDraftChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              onAsk();
            }
          }}
        />
        {dictationEnabled && !noModels && (
          <VoiceButton disabled={pending} onText={onText} onError={onVoiceError} />
        )}
        <Button
          type="submit"
          size="icon"
          aria-label="Enviar pregunta"
          disabled={pending || noModels || !draft.trim()}
        >
          <SendHorizontal />
        </Button>
      </div>
    </>
  );
}

function CalculationDetail({ detalle }: Readonly<{ detalle: ReplyDetail }>) {
  return (
    <Collapsible className="mt-2">
      <CollapsibleTrigger className="group/detail flex items-center gap-1 text-xs font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded">
        Ver detalles del cálculo
        <ChevronDown
          className="size-3.5 transition-transform group-data-panel-open/detail:rotate-180"
          aria-hidden
        />
      </CollapsibleTrigger>
      <CollapsibleContent>
        <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 rounded-md border bg-background/60 p-2.5 text-xs">
          <dt className="text-muted-foreground">
            {detalle.tipo === "consulta" ? "Consulta" : "Cuenta"}
          </dt>
          <dd className="font-medium">{detalle.cuenta}</dd>
          <dt className="text-muted-foreground">Período</dt>
          <dd className="font-medium">{detalle.periodo}</dd>
          {detalle.filas.map((row) => (
            <div key={row.etiqueta} className="contents">
              <dt className="text-muted-foreground">{row.etiqueta}</dt>
              <dd className="font-medium tabular-nums">{row.valor}</dd>
            </div>
          ))}
        </dl>
        {detalle.nota && (
          <p className="mt-1.5 text-[11px] leading-snug text-muted-foreground">{detalle.nota}</p>
        )}
      </CollapsibleContent>
    </Collapsible>
  );
}

const STAGE_LABELS: Record<Diagnostic["etapas"][number]["etapa"], string> = {
  prefiltro: "Prefiltro de seguridad",
  interpretacion: "Interpretación (OpenAI)",
  plan: "Plan de consulta",
  recuperacion: "Recuperación RAG",
  generacion_sql: "Generación SQL (XiYanSQL + QLoRA)",
  validacion_sql: "Validación SQL",
  ejecucion_sql: "Ejecución en PostgreSQL",
  calculo: "Cálculo financiero",
  explicacion: "Redacción (OpenAI)",
};

/** Traza técnica: solo llega en modo diagnóstico autorizado (cuentas evaluadoras). */
/** Qué recuperador respondió: Milvus (corpus aprobado) o el catálogo de módulos local; nunca se deduce de más. */
function ragLabel(trace: Diagnostic): string {
  if (trace.fuente_rag !== "semantico") return trace.fuente_rag ?? "";
  if (trace.indice_rag === "milvus") return "Milvus/E5 + léxico";
  if (trace.indice_rag === "local") return "E5 local + léxico";
  return "semántico + léxico";
}

function TechnicalTrace({ trace }: Readonly<{ trace: Diagnostic }>) {
  const model = trace.modelo_sql;
  const stageKeyCounts = new Map<string, number>();
  return (
    <Collapsible className="mt-2">
      <CollapsibleTrigger className="group/trace flex items-center gap-1 text-xs font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded">
        Ver traza técnica
        <ChevronDown
          className="size-3.5 transition-transform group-data-panel-open/trace:rotate-180"
          aria-hidden
        />
      </CollapsibleTrigger>
      <CollapsibleContent>
        <div className="mt-2 space-y-2 rounded-md border bg-background/60 p-2.5 text-[11px] leading-snug">
          <ol className="space-y-0.5">
            {trace.etapas.map((stage) => {
              const signature = [stage.etapa, stage.estado, stage.codigo ?? "", stage.ms].join(":");
              const occurrence = stageKeyCounts.get(signature) ?? 0;
              stageKeyCounts.set(signature, occurrence + 1);
              return (
                <li
                  key={diagnosticStageKey(stage, occurrence)}
                  className="flex justify-between gap-2"
                >
                  <span className={stage.estado === "fallo" ? "text-destructive" : undefined}>
                    {stage.estado === "ok" ? "✓" : "✗"} {STAGE_LABELS[stage.etapa]}
                    {stage.codigo ? ` · ${stage.codigo}` : ""}
                  </span>
                  <span className="tabular-nums text-muted-foreground">{stage.ms} ms</span>
                </li>
              );
            })}
          </ol>
          {trace.ruta && (
            <p>
              <span className="text-muted-foreground">Ruta: </span>
              <span className="font-medium">{diagnosticRouteLabel(trace.ruta)}</span>
              {trace.tablas_rag.length > 0 && (
                <span className="text-muted-foreground"> · RAG: {trace.tablas_rag.join(", ")}</span>
              )}
              {trace.tablas_prompt.length > 0 && (
                <span className="text-muted-foreground">
                  {" "}
                  · Esquema enviado: {trace.tablas_prompt.join(", ")}
                </span>
              )}
            </p>
          )}
          <p>
            <span className="text-muted-foreground">Tipo de consulta: </span>
            <span className="font-mono">{diagnosticQueryLabel(trace)}</span>
            {trace.periodo && (
              <span className="text-muted-foreground">
                {" "}
                · {trace.periodo.desde} a {trace.periodo.hasta}
              </span>
            )}
          </p>
          {trace.concepto && (
            <p>
              <span className="text-muted-foreground">Concepto contable: </span>
              <span className="font-mono">{trace.concepto}</span>
              {trace.ajuste && (
                <span className="text-muted-foreground">
                  {" "}
                  · consulta ajustada al concepto ({trace.ajuste})
                </span>
              )}
            </p>
          )}
          {model ? (
            <p>
              <span className="text-muted-foreground">Modelo SQL: </span>
              {model.base} + adaptador <span className="font-medium">{model.adaptador}</span> ·{" "}
              {model.latencia_ms} ms · {model.tokens_prompt}/{model.tokens_salida} tokens
            </p>
          ) : (
            <p className="text-muted-foreground">
              El modelo de SQL no fue invocado en esta consulta.
            </p>
          )}
          {trace.sql_previo && (
            <div>
              <p className="text-muted-foreground">
                Primer intento del modelo (corregido una vez: {trace.reintento})
              </p>
              <pre className="mt-0.5 max-h-24 overflow-auto whitespace-pre-wrap break-all rounded bg-muted p-1.5 font-mono">
                {trace.sql_previo}
              </pre>
            </div>
          )}
          {trace.sql_generado && (
            <div>
              <p className="text-muted-foreground">SQL generado por el modelo</p>
              <pre className="mt-0.5 max-h-32 overflow-auto whitespace-pre-wrap break-all rounded bg-muted p-1.5 font-mono">
                {trace.sql_generado}
              </pre>
            </div>
          )}
          {trace.sql_validado && (
            <div>
              <p className="text-muted-foreground">SQL validado y ejecutado</p>
              <pre className="mt-0.5 max-h-32 overflow-auto whitespace-pre-wrap break-all rounded bg-muted p-1.5 font-mono">
                {trace.sql_validado}
              </pre>
            </div>
          )}
          {trace.motivos_rechazo.length > 0 && (
            <p>Motivos de rechazo: {trace.motivos_rechazo.join(", ")}</p>
          )}
          <p className="text-muted-foreground">
            Filas: {trace.filas ?? "—"} · Fragmentos RAG: {trace.fragmentos_rag ?? "—"}
            {trace.fuente_rag ? ` (${ragLabel(trace)})` : ""} · Total: {trace.duracion_total_ms} ms
          </p>
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
}

function ResultTable({ tabla }: Readonly<{ tabla: AgentTable }>) {
  const rowKeyCounts = new Map<string, number>();
  return (
    <div className="mt-2 max-h-64 overflow-auto rounded-md border bg-background/60">
      <table className="w-full border-collapse text-xs">
        <thead className="sticky top-0 bg-muted">
          <tr>
            {tabla.columnas.map((columna) => (
              <th
                key={columna}
                scope="col"
                className="whitespace-nowrap px-2 py-1.5 text-left font-semibold"
              >
                {columna}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {tabla.filas.map((fila) => {
            const signature = JSON.stringify(fila);
            const occurrence = rowKeyCounts.get(signature) ?? 0;
            rowKeyCounts.set(signature, occurrence + 1);
            return (
              <tr key={`${signature}:${occurrence}`} className="border-t">
                {tabla.columnas.map((columna, cellIndex) => {
                  const celda = fila[cellIndex];
                  return (
                    <td key={columna} className="whitespace-nowrap px-2 py-1 tabular-nums">
                      {celda ?? <span className="text-muted-foreground">—</span>}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function ExecutedQuery({ sql }: Readonly<{ sql: string }>) {
  return (
    <Collapsible className="mt-2">
      <CollapsibleTrigger className="group/sql flex items-center gap-1 text-xs font-medium text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded">
        Ver consulta ejecutada (solo lectura)
        <ChevronDown
          className="size-3.5 transition-transform group-data-panel-open/sql:rotate-180"
          aria-hidden
        />
      </CollapsibleTrigger>
      <CollapsibleContent>
        <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap wrap-break-word rounded-md border bg-background/60 p-2 text-[11px] leading-snug">
          {sql}
        </pre>
      </CollapsibleContent>
    </Collapsible>
  );
}

function AssistantBubble({
  message,
}: Readonly<{ message: Extract<ChatMessage, { rol: "asistente" }> }>) {
  let tone = "border-amber-500/30 bg-amber-500/10";
  if (message.estado === "error") tone = "border-destructive/30 bg-destructive/10 text-destructive";
  else if (message.estado === "respondida") tone = "bg-muted";
  let Icon = Info;
  if (message.estado === "error") Icon = AlertCircle;
  if (message.estado === "requiere_aclaracion") Icon = CircleHelp;
  const showIcon = message.estado !== "respondida";
  return (
    <div className="flex justify-start">
      <div
        className={cn(
          "max-w-[88%] rounded-2xl rounded-bl-sm border border-transparent px-3 py-2 text-sm leading-relaxed",
          tone,
        )}
      >
        <p className="flex gap-1.5">
          {showIcon && <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />}
          <span>{message.texto}</span>
        </p>
        {message.codigo && (
          <p
            className="mt-1 font-mono text-[10px] opacity-80"
            title="Código del componente que falló"
          >
            {message.codigo}
          </p>
        )}
        {message.detalle && <CalculationDetail detalle={message.detalle} />}
        {message.tabla && <ResultTable tabla={message.tabla} />}
        {message.sql && <ExecutedQuery sql={message.sql} />}
        {message.diagnostico && <TechnicalTrace trace={message.diagnostico} />}
      </div>
    </div>
  );
}

export default function AssistantWidget() {
  const pathname = usePathname();
  const [status, setStatus] = useState<Status | null>(null);
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [slow, setSlow] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [model, setModel] = useState<AssistantModelId>(DEFAULT_MODEL);
  const [state, dispatch] = useReducer(conversationReducer, initialConversation);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const slowTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onLogin = pathname === "/login" || pathname?.startsWith("/login/");

  // Al llegar a /login (cierre de sesión) se borra todo: estado ajustado durante el render.
  const [wasOnLogin, setWasOnLogin] = useState(onLogin);
  if (onLogin !== wasOnLogin) {
    setWasOnLogin(onLogin);
    if (onLogin) {
      setStatus(null);
      setOpen(false);
      setExpanded(false);
      dispatch({ type: "reset", userKey: null });
    }
  }

  // Estado del asistente y usuario actual: se revisa al navegar. Si cambia el usuario o la sesión
  // deja de ser válida, el historial se borra.
  useEffect(() => {
    if (onLogin) return;
    const controller = new AbortController();
    fetch("/api/assistant", { cache: "no-store", signal: controller.signal })
      .then((r) => r.json().catch(() => null))
      .then((data: Status | null) => {
        const key = userKeyFrom(data);
        setStatus(data?.enabled ? data : null);
        // El modelo elegido debe seguir disponible; si no, se usa el predeterminado del servidor.
        setModel((selected) => {
          const ids = (data?.modelos ?? []).map((m) => m.id);
          if (ids.includes(selected)) return selected;
          const fallback = data?.modeloPredeterminado;
          return isModelId(fallback) ? fallback : DEFAULT_MODEL;
        });
        if (key !== state.userKey) dispatch({ type: "reset", userKey: key });
        if (!key) {
          setOpen(false);
          setExpanded(false);
        }
      })
      .catch(() => undefined);
    return () => controller.abort();
  }, [pathname, onLogin, state.userKey]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [state.messages.length, state.pending, open]);

  useEffect(
    () => () => {
      if (slowTimer.current) clearTimeout(slowTimer.current);
    },
    [],
  );

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open, expanded]);

  // Esc sale de la vista ampliada (no cierra el asistente).
  useEffect(() => {
    if (!expanded) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setExpanded(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [expanded]);

  const ask = useCallback(
    async (question: string) => {
      const texto = question.trim().slice(0, MAX_MESSAGE_CHARS);
      if (!texto || state.pending || !status?.modelos?.length) return;
      const historial = historyForRequest({
        ...state,
        messages: [...state.messages, { id: "", rol: "usuario", texto }],
      });
      dispatch({ type: "send", id: newId(), texto });
      setDraft("");
      setSlow(false);
      slowTimer.current = setTimeout(() => setSlow(true), SLOW_QUERY_MS);
      try {
        const response = await fetch("/api/assistant", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          cache: "no-store",
          body: JSON.stringify({ mensaje: texto, historial, ruta: pathname, modelo: model }),
        });
        const data = await response.json().catch(() => null);
        if (
          response.ok &&
          data &&
          typeof data.texto === "string" &&
          typeof data.estado === "string"
        ) {
          dispatch({
            type: "reply",
            id: newId(),
            estado: data.estado,
            texto: data.texto,
            detalle: data.detalle ?? null,
            tabla: data.tabla ?? null,
            sql: typeof data.sql === "string" ? data.sql : null,
            diagnostico: data.diagnostico ?? undefined,
          });
        } else {
          const errorText = typeof data?.error === "string" ? data.error : CONNECTION_ERROR;
          dispatch({
            type: "error",
            id: newId(),
            texto: errorText,
            codigo: typeof data?.codigo === "string" ? data.codigo : undefined,
            diagnostico: data?.diagnostico ?? undefined,
          });
          if (response.status === 401) setStatus(null);
        }
      } catch {
        dispatch({ type: "error", id: newId(), texto: CONNECTION_ERROR });
      } finally {
        if (slowTimer.current) clearTimeout(slowTimer.current);
        slowTimer.current = null;
        setSlow(false);
      }
    },
    [state, pathname, model, status],
  );

  const minimize = () => {
    setOpen(false);
    setExpanded(false);
  };
  const closeAndReset = () => {
    setOpen(false);
    setExpanded(false);
    dispatch({ type: "reset", userKey: state.userKey });
  };

  if (onLogin || !status?.enabled) return null;
  const isAccountingReport = Boolean(pathname?.startsWith("/accounting/reports/"));
  const reportName = reportNameForPath(pathname);

  const reportSuggestions = isAccountingReport
    ? [
        `¿Qué interpretación y diagnóstico financiero puedes darme sobre ${reportName}?`,
        `¿Cuáles son las principales alertas o variaciones en ${reportName}?`,
        `¿Qué ratios o recomendaciones de liquidez y rentabilidad sugieres para ${reportName}?`,
      ]
    : [];
  const suggestions = [...new Set([...(status?.suggestions ?? []), ...reportSuggestions])];
  // El dictado solo rellena la caja: el usuario revisa el texto y lo envía él mismo.
  const appendDictation = (text: string) => {
    setVoiceError(null);
    setDraft((previous) => dictationWithSeparator(previous, text));
    inputRef.current?.focus();
  };
  const models = status.modelos ?? [];
  const noModels = models.length === 0;
  const current = MODEL_INFO[model];
  const isAgent = model === "gemini-erp" || model === "groq-erp"; // agentes de solo lectura sobre el ERP
  const agentName = current.nombre;

  return (
    <div
      className={cn(
        "pointer-events-none fixed inset-0 z-50 flex items-end justify-end",
        expanded ? "p-0" : "p-3 sm:p-5",
      )}
    >
      {open && (
        <section
          aria-label="Asistente financiero"
          className={cn(
            "pointer-events-auto absolute flex flex-col overflow-hidden bg-card text-card-foreground animate-in fade-in",
            expanded
              ? "inset-0"
              : "bottom-20 right-3 h-[min(620px,calc(100dvh-7rem))] w-[min(400px,calc(100vw-1.5rem))] rounded-xl border shadow-2xl slide-in-from-bottom-2 sm:right-5",
          )}
        >
          <AssistantPanelHeader
            expanded={expanded}
            noModels={noModels}
            isAgent={isAgent}
            fakeData={status.fakeData}
            agentName={agentName}
            onToggleExpanded={() => setExpanded((value) => !value)}
            onMinimize={minimize}
            onClose={closeAndReset}
          />

          <div
            ref={scrollRef}
            className={cn("flex-1 overflow-y-auto py-3", expanded ? "px-4 sm:px-6" : "px-3")}
            aria-live="polite"
          >
            <div className={cn("space-y-3", expanded && "mx-auto w-full max-w-3xl")}>
              <AssistantMessages
                messages={state.messages}
                pending={state.pending}
                slow={slow}
                suggestions={suggestions}
                noModels={noModels}
                isAgent={isAgent}
                fakeData={status.fakeData}
                agentName={agentName}
                expanded={expanded}
                onAsk={(suggestion) => void ask(suggestion)}
              />
            </div>
          </div>

          <form
            className={cn("border-t bg-background py-2.5", expanded ? "px-4 sm:px-6" : "px-3")}
            onSubmit={(event) => {
              event.preventDefault();
              void ask(draft);
            }}
          >
            <div className={cn("space-y-2", expanded && "mx-auto w-full max-w-3xl")}>
              {!noModels && (
                <AssistantModelSelector
                  models={models}
                  model={model}
                  pending={state.pending}
                  onChange={setModel}
                />
              )}
              <AssistantComposer
                inputRef={inputRef}
                draft={draft}
                pending={state.pending}
                noModels={noModels}
                dictationEnabled={status.dictado}
                expanded={expanded}
                voiceError={voiceError}
                onDraftChange={setDraft}
                onText={appendDictation}
                onVoiceError={setVoiceError}
                onAsk={() => void ask(draft)}
              />
            </div>
          </form>
        </section>
      )}

      <Button
        type="button"
        size="icon-lg"
        aria-label={open ? "Minimizar asistente financiero" : "Abrir asistente financiero"}
        aria-expanded={open}
        title="Asistente financiero"
        className="pointer-events-auto relative size-14 rounded-full shadow-lg"
        onClick={() => setOpen((value) => !value)}
      >
        {open ? <ChevronDown className="size-6" /> : <MessageCircle className="size-6" />}
        {!open && state.messages.length > 0 && (
          <span
            className="absolute -right-0.5 -top-0.5 size-3 rounded-full border-2 border-background bg-amber-500"
            aria-hidden
          />
        )}
      </Button>
    </div>
  );
}
