"use client";

import { useEffect, useMemo, useState } from "react";
import { Check, RefreshCw, ShieldAlert, TerminalSquare } from "lucide-react";
import { toast } from "sonner";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import type { DeveloperSettingDto } from "@/lib/services/settings/developer-settings.service";

const errorMessage = (err: unknown, fallback: string) =>
  err instanceof Error && err.message ? err.message : fallback;
const ASSISTANT_MODE_KEYS = [
  "assistant.demo",
  "assistant.eval",
  "assistant.allow_production_eval",
] as const;
type AssistantModeValue = "off" | "demo" | "preview" | "production";
const ASSISTANT_MODES: {
  value: AssistantModeValue;
  label: string;
  shortLabel: string;
}[] = [
  { value: "off", label: "Apagado", shortLabel: "Apagado" },
  { value: "demo", label: "Demo en local", shortLabel: "Demo local" },
  { value: "preview", label: "En Preview", shortLabel: "Preview" },
  { value: "production", label: "En producción", shortLabel: "Producción" },
];

function modeFromSettings(settings: DeveloperSettingDto[]): AssistantModeValue {
  const enabled = new Set(
    settings.filter((setting) => setting.enabled).map((setting) => setting.key),
  );
  if (enabled.has("assistant.eval"))
    return enabled.has("assistant.allow_production_eval")
      ? "production"
      : "preview";
  return enabled.has("assistant.demo") ? "demo" : "off";
}

export default function DeveloperSettingsPage() {
  const [settings, setSettings] = useState<DeveloperSettingDto[]>([]);
  const [canEdit, setCanEdit] = useState(false);
  const [loading, setLoading] = useState(true);
  const [pendingKey, setPendingKey] = useState<string | null>(null);
  const [confirmProduction, setConfirmProduction] = useState(false);
  const [assistantModeDraft, setAssistantModeDraft] =
    useState<AssistantModeValue | null>(null);

  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let active = true;
    fetch("/api/settings/developer")
      .then(async (res) => {
        const json = await res.json().catch(() => ({}));
        if (!res.ok)
          throw new Error(json.error || "No se pudo cargar la configuración.");
        return json as { data: DeveloperSettingDto[]; canEdit?: boolean };
      })
      .then((json) => {
        if (!active) return;
        setSettings(json.data);
        setCanEdit(json.canEdit === true);
      })
      .catch(
        (err) =>
          active &&
          toast.error(errorMessage(err, "Error al cargar la configuración.")),
      )
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [reloadTick]);

  const reload = () => {
    setLoading(true);
    setReloadTick((tick) => tick + 1);
  };

  const groups = useMemo(() => {
    const byGroup = new Map<string, DeveloperSettingDto[]>();
    for (const setting of settings)
      byGroup.set(setting.group, [
        ...(byGroup.get(setting.group) ?? []),
        setting,
      ]);
    return [...byGroup.entries()];
  }, [settings]);

  const savedAssistantMode = useMemo(
    () => modeFromSettings(settings),
    [settings],
  );
  const assistantMode = assistantModeDraft ?? savedAssistantMode;

  const setAssistantMode = async (mode: AssistantModeValue) => {
    if (mode === "production") {
      setConfirmProduction(true);
      return;
    }
    await applyAssistantMode(mode);
  };

  const applyAssistantMode = async (mode: AssistantModeValue) => {
    setPendingKey("assistant-mode");
    setAssistantModeDraft(mode);
    try {
      const target: Record<(typeof ASSISTANT_MODE_KEYS)[number], boolean> = {
        "assistant.demo": mode === "demo",
        "assistant.eval": mode === "preview" || mode === "production",
        "assistant.allow_production_eval": mode === "production",
      };
      // Escribe primero las banderas activas y al final apaga las anteriores,
      // para que el modo local no caiga a "desactivado" durante el cambio.
      const orderedKeys = [...ASSISTANT_MODE_KEYS].sort(
        (a, b) => Number(target[b]) - Number(target[a]),
      );
      const changed = orderedKeys.flatMap((key) => {
        const current = settings.find((setting) => setting.key === key);
        return !current || current.enabled === target[key]
          ? []
          : [{ key, current }];
      });
      let latest = settings;
      for (const { key, current } of changed) {
        const res = await fetch("/api/settings/developer", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ key, enabled: target[key] }),
        });
        const json = await res.json().catch(() => ({}));
        if (!res.ok)
          throw new Error(
            json.error || `No se pudo actualizar ${current.label}.`,
          );
        latest = json.data as DeveloperSettingDto[];
      }
      setSettings(latest);
      const labels: Record<AssistantModeValue, string> = {
        off: "desactivado",
        demo: "demostración local",
        preview: "evaluación en Preview",
        production: "evaluación en producción",
      };
      toast.success(`Modo del asistente: ${labels[mode]}.`);
    } catch (err) {
      toast.error(
        errorMessage(err, "No se pudo guardar el modo del asistente."),
      );
      reload();
    } finally {
      setAssistantModeDraft(null);
      setPendingKey(null);
    }
  };

  const save = async (setting: DeveloperSettingDto, enabled: boolean) => {
    setPendingKey(setting.key);
    try {
      const res = await fetch("/api/settings/developer", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key: setting.key, enabled }),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok)
        throw new Error(json.error || "No se pudo guardar la opción.");
      setSettings(json.data);
      toast.success(`${setting.label}: ${enabled ? "encendido" : "apagado"}.`);
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo guardar la opción."));
    } finally {
      setPendingKey(null);
    }
  };

  const saveValue = async (setting: DeveloperSettingDto, value: string) => {
    setPendingKey(setting.key);
    try {
      const res = await fetch("/api/settings/developer", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key: setting.key, value }),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok)
        throw new Error(json.error || "No se pudo guardar el modelo.");
      setSettings(json.data);
      toast.success(
        `${setting.label}: ${setting.options?.find((option) => option.value === value)?.label ?? value}.`,
      );
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo guardar el modelo."));
    } finally {
      setPendingKey(null);
    }
  };

  return (
    <>
      <ModuleHeader
        title="Desarrollador"
        subtitle="Interruptores del sistema que antes se configuraban en variables de entorno"
        icon={TerminalSquare}
        iconClassName="bg-slate-100 text-slate-800"
        enableRefresh
        refreshing={loading}
        onRefresh={reload}
      />

      <main className="flex-1 p-4 sm:p-6 max-w-7xl mx-auto w-full space-y-4">
        <p className="text-xs text-muted-foreground">
          Los cambios se aplican en segundos y quedan en la auditoría. Las
          claves, tokens y URLs siguen en el entorno del servidor.
          {!canEdit && !loading ? " Solo tienes permiso de lectura." : ""}
        </p>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 items-start">
          {groups.map(([group, items]) => (
            <Card
              key={group}
              className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-slate-900 border-border shadow-xs space-y-1"
            >
              <h3 className="font-bold text-sm text-foreground pb-2 border-b border-border">
                {group}
              </h3>
              <ul className="divide-y divide-border">
                {group === "General" ? (
                  <>
                    <li className="space-y-3 py-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <label
                          id="assistant-mode-label"
                          className="text-sm font-semibold text-foreground"
                        >
                          Modo del asistente
                        </label>
                        {assistantMode === "production" ? (
                          <Badge
                            variant="outline"
                            className="gap-1 text-[10px] border-amber-300 text-amber-700"
                          >
                            <ShieldAlert className="w-3 h-3" /> Sensible
                          </Badge>
                        ) : null}
                      </div>
                      <div
                        className="space-y-2"
                        aria-busy={pendingKey === "assistant-mode"}
                      >
                        <div className="grid grid-cols-4 gap-1.5 px-1">
                          {ASSISTANT_MODES.map((mode) => {
                            const selected = assistantMode === mode.value;
                            return (
                              <span
                                key={mode.value}
                                title={mode.label}
                                className={`flex min-h-9 flex-col items-center justify-center rounded-md px-0.5 py-1 text-center text-xs font-semibold leading-tight transition-colors ${selected ? "text-foreground" : "text-muted-foreground"}`}
                              >
                                <span className="block sm:hidden">
                                  {mode.shortLabel}
                                </span>
                                <span className="hidden sm:block">
                                  {mode.label}
                                </span>
                                <span
                                  className={`mx-auto mt-1 block h-1 w-1 rounded-full transition-colors ${selected ? "bg-primary" : "bg-transparent"}`}
                                  aria-hidden="true"
                                />
                              </span>
                            );
                          })}
                        </div>
                        <div
                          role="radiogroup"
                          aria-labelledby="assistant-mode-label"
                          className="relative h-10 rounded-full border border-border bg-muted/70 p-1 shadow-inner"
                        >
                          <div className="pointer-events-none absolute inset-1 grid grid-cols-4">
                            <span className="col-start-1 row-start-1 flex items-center justify-center text-muted-foreground/60">
                              <span className="h-1 w-1 rounded-full bg-current" />
                            </span>
                            <span className="col-start-2 row-start-1 flex items-center justify-center text-muted-foreground/60">
                              <span className="h-1 w-1 rounded-full bg-current" />
                            </span>
                            <span className="col-start-3 row-start-1 flex items-center justify-center text-muted-foreground/60">
                              <span className="h-1 w-1 rounded-full bg-current" />
                            </span>
                            <span className="col-start-4 row-start-1 flex items-center justify-center text-muted-foreground/60">
                              <span className="h-1 w-1 rounded-full bg-current" />
                            </span>
                          </div>
                          <div className="pointer-events-none absolute inset-1">
                            <span
                              className="absolute left-0 top-0 grid h-full w-1/4 place-items-center rounded-full border border-primary/20 bg-background text-primary shadow-md transition-transform duration-300 ease-out"
                              style={{
                                transform: `translateX(${ASSISTANT_MODES.findIndex((mode) => mode.value === assistantMode) * 100}%)`,
                              }}
                              aria-hidden="true"
                            >
                              {pendingKey === "assistant-mode" ? (
                                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                              ) : (
                                <span className="h-3 w-3 rounded-full border-2 border-current bg-primary/10" />
                              )}
                            </span>
                          </div>
                          <div className="absolute inset-0 grid grid-cols-4">
                            {ASSISTANT_MODES.map((mode) => (
                              <button
                                key={mode.value}
                                type="button"
                                role="radio"
                                aria-checked={assistantMode === mode.value}
                                aria-label={mode.label}
                                disabled={
                                  !canEdit || loading || pendingKey !== null
                                }
                                onClick={() =>
                                  assistantMode !== mode.value &&
                                  void setAssistantMode(mode.value)
                                }
                                className="rounded-full cursor-pointer disabled:cursor-not-allowed"
                              />
                            ))}
                          </div>
                        </div>
                        {assistantModeDraft &&
                        pendingKey === "assistant-mode" ? (
                          <p className="flex items-center gap-1 text-[11px] text-muted-foreground">
                            <Check className="h-3 w-3" /> Guardando{" "}
                            {
                              ASSISTANT_MODES.find(
                                (mode) => mode.value === assistantModeDraft,
                              )?.label
                            }
                            …
                          </p>
                        ) : null}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {assistantMode === "off" &&
                          "El asistente queda apagado en todos los entornos."}
                        {assistantMode === "demo" &&
                          "Disponible únicamente en desarrollo local; el servidor lo bloquea en producción."}
                        {assistantMode === "preview" &&
                          "Disponible en despliegues Preview de Vercel. No habilita Production."}
                        {assistantMode === "production" &&
                          "Habilita la evaluación en Production. Requiere cuentas evaluadoras configuradas y confirmación explícita."}
                      </p>
                      <p className="text-[11px] text-muted-foreground/80">
                        Cambio auditado · aplica en unos segundos
                      </p>
                    </li>
                    {items
                      .filter(
                        (setting) =>
                          !ASSISTANT_MODE_KEYS.includes(
                            setting.key as (typeof ASSISTANT_MODE_KEYS)[number],
                          ),
                      )
                      .map((setting) => (
                        <li
                          key={setting.key}
                          className="flex items-start justify-between gap-4 py-3"
                        >
                          <div className="min-w-0 space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <label
                                htmlFor={setting.key}
                                className="text-sm font-semibold text-foreground"
                              >
                                {setting.label}
                              </label>
                              {setting.sensitive ? (
                                <Badge
                                  variant="outline"
                                  className="gap-1 text-[10px] border-amber-300 text-amber-700"
                                >
                                  <ShieldAlert className="w-3 h-3" /> Sensible
                                </Badge>
                              ) : null}
                            </div>
                            <p className="text-xs text-muted-foreground">
                              {setting.description}
                            </p>
                            <p className="text-[11px] text-muted-foreground/80 break-words">
                              <code>{setting.key}</code>
                              {setting.updatedAt
                                ? ` · ${setting.updatedBy ?? "—"}, ${new Date(setting.updatedAt).toLocaleString("es-PE")}`
                                : " · sin cambios"}
                            </p>
                          </div>
                          {setting.options ? (
                            <Select
                              value={
                                setting.value ?? setting.options[0]?.value ?? ""
                              }
                              disabled={
                                !canEdit || loading || pendingKey !== null
                              }
                              onValueChange={(value) =>
                                value && void saveValue(setting, value)
                              }
                            >
                              <SelectTrigger
                                id={setting.key}
                                aria-label={setting.label}
                                className="mt-1 h-9 max-w-48 rounded-lg bg-background text-xs font-medium shadow-sm"
                              >
                                <SelectValue>
                                  {setting.options.find(
                                    (option) => option.value === setting.value,
                                  )?.label ??
                                    setting.options[0]?.label ??
                                    "Selecciona un modelo"}
                                </SelectValue>
                              </SelectTrigger>
                              <SelectContent>
                                {setting.options.map((option) => (
                                  <SelectItem
                                    key={option.value}
                                    value={option.value}
                                    className="text-xs"
                                  >
                                    {option.label}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          ) : (
                            <Switch
                              id={setting.key}
                              checked={setting.enabled}
                              disabled={
                                !canEdit ||
                                loading ||
                                pendingKey === setting.key
                              }
                              onCheckedChange={(checked) =>
                                void save(setting, checked)
                              }
                              className="mt-1 shrink-0 cursor-pointer"
                            />
                          )}
                        </li>
                      ))}
                  </>
                ) : (
                  items.map((setting) => (
                    <li
                      key={setting.key}
                      className="flex items-start justify-between gap-4 py-3"
                    >
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <label
                            htmlFor={setting.key}
                            className="text-sm font-semibold text-foreground"
                          >
                            {setting.label}
                          </label>
                          {setting.sensitive ? (
                            <Badge
                              variant="outline"
                              className="gap-1 text-[10px] border-amber-300 text-amber-700"
                            >
                              <ShieldAlert className="w-3 h-3" /> Sensible
                            </Badge>
                          ) : null}
                        </div>
                        <p className="text-xs text-muted-foreground">
                          {setting.description}
                        </p>
                        <p className="text-[11px] text-muted-foreground/80 break-words">
                          <code>{setting.key}</code>
                          {setting.updatedAt
                            ? ` · ${setting.updatedBy ?? "—"}, ${new Date(setting.updatedAt).toLocaleString("es-PE")}`
                            : " · sin cambios"}
                        </p>
                      </div>
                      {setting.options ? (
                        <Select
                          value={
                            setting.value ?? setting.options[0]?.value ?? ""
                          }
                          disabled={!canEdit || loading || pendingKey !== null}
                          onValueChange={(value) =>
                            value && void saveValue(setting, value)
                          }
                        >
                          <SelectTrigger
                            id={setting.key}
                            aria-label={setting.label}
                            className="mt-1 h-9 max-w-48 rounded-lg bg-background text-xs font-medium shadow-sm"
                          >
                            <SelectValue>
                              {setting.options.find(
                                (option) => option.value === setting.value,
                              )?.label ??
                                setting.options[0]?.label ??
                                "Selecciona un modelo"}
                            </SelectValue>
                          </SelectTrigger>
                          <SelectContent>
                            {setting.options.map((option) => (
                              <SelectItem
                                key={option.value}
                                value={option.value}
                                className="text-xs"
                              >
                                {option.label}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      ) : (
                        <Switch
                          id={setting.key}
                          checked={setting.enabled}
                          disabled={
                            !canEdit || loading || pendingKey === setting.key
                          }
                          onCheckedChange={(checked) =>
                            void save(setting, checked)
                          }
                          className="mt-1 shrink-0 cursor-pointer"
                        />
                      )}
                    </li>
                  ))
                )}
              </ul>
            </Card>
          ))}
        </div>
      </main>

      <AlertDialog open={confirmProduction} onOpenChange={setConfirmProduction}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              ¿Habilitar la evaluación en producción?
            </AlertDialogTitle>
            <AlertDialogDescription>
              Se activarán el modo evaluación y el permiso de producción. Sólo
              podrán usarlo las cuentas configuradas en
              AI_ASSISTANT_EVAL_USER_IDS. El asistente sigue sujeto a
              autenticación y permisos del ERP.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                setConfirmProduction(false);
                void applyAssistantMode("production");
              }}
            >
              Habilitar temporalmente
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
