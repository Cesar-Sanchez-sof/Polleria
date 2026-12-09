"use client";

import { Download, FileJson2, FileText, RefreshCw, Route, ShieldCheck } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { Button } from "@/components/ui/button";

type Operation = { tags?: string[]; description?: string };
type ApiSpec = {
  info: { title: string; version: string; description?: string };
  paths: Record<string, Record<string, Operation>>;
};

const SWAGGER_CDN = "https://unpkg.com/swagger-ui-dist@5";

function loadScript(id: string, src: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const existing = document.getElementById(id) as HTMLScriptElement | null;
    if (existing?.dataset.loaded === "true") return resolve();
    const script = existing ?? document.createElement("script");
    if (!existing) {
      script.id = id;
      script.src = src;
      document.body.appendChild(script);
    }
    script.addEventListener(
      "load",
      () => {
        script.dataset.loaded = "true";
        resolve();
      },
      { once: true },
    );
    script.addEventListener("error", () => reject(new Error("No se pudo cargar Swagger UI.")), {
      once: true,
    });
  });
}

export default function ApiDocs() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [spec, setSpec] = useState<ApiSpec | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);

  const reload = useCallback(() => setRevision((value) => value + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const response = await fetch("/api/openapi", {
          cache: "no-store",
          signal: controller.signal,
        });
        if (!response.ok)
          throw new Error(
            response.status === 401
              ? "Inicia sesión para consultar la documentación."
              : `No se pudo cargar la especificación (HTTP ${response.status}).`,
          );
        const nextSpec = (await response.json()) as ApiSpec;
        if (!nextSpec.paths || !nextSpec.info)
          throw new Error("La especificación OpenAPI está incompleta.");
        if (!document.getElementById("swagger-ui-css")) {
          const link = document.createElement("link");
          link.id = "swagger-ui-css";
          link.rel = "stylesheet";
          link.href = `${SWAGGER_CDN}/swagger-ui.css`;
          document.head.appendChild(link);
        }
        const swaggerWindow = window as typeof window & {
          SwaggerUIBundle?: ((options: Record<string, unknown>) => void) & {
            presets: { apis: unknown };
          };
        };
        if (!swaggerWindow.SwaggerUIBundle)
          await loadScript("swagger-ui-bundle", `${SWAGGER_CDN}/swagger-ui-bundle.js`);
        if (controller.signal.aborted || !containerRef.current) return;
        if (!swaggerWindow.SwaggerUIBundle) throw new Error("Swagger UI no está disponible.");
        swaggerWindow.SwaggerUIBundle({
          spec: nextSpec,
          domNode: containerRef.current,
          deepLinking: true,
          filter: true,
          docExpansion: "list",
          defaultModelsExpandDepth: -1,
          presets: [swaggerWindow.SwaggerUIBundle.presets.apis],
          layout: "BaseLayout",
        });
        setSpec(nextSpec);
      } catch (cause) {
        if (!controller.signal.aborted)
          setError(cause instanceof Error ? cause.message : "No se pudo cargar la documentación.");
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [revision]);

  const counts = useMemo(() => {
    if (!spec) return { routes: 0, operations: 0, groups: 0 };
    const operations = Object.values(spec.paths).flatMap((path) =>
      Object.entries(path)
        .filter(([method]) => ["get", "post", "put", "patch", "delete"].includes(method))
        .map(([, operation]) => operation),
    );
    return {
      routes: Object.keys(spec.paths).length,
      operations: operations.length,
      groups: new Set(operations.flatMap((operation) => operation.tags ?? [])).size,
    };
  }, [spec]);

  const download = () => {
    if (!spec) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(spec, null, 2)], { type: "application/json" }),
    );
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "los-betos-openapi.json";
    anchor.click();
    URL.revokeObjectURL(url);
  };

  return (
    <>
      <ModuleHeader
        title="Documentación API"
        subtitle="Rutas, permisos y casos de uso del ERP"
        icon={FileText}
      />
      <main className="min-w-0 space-y-5 bg-background p-4 sm:p-6">
        <div className="rounded-2xl border border-border bg-card p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                Especificación OpenAPI 3.0
              </p>
              <h1 className="mt-1 text-xl font-bold text-foreground">
                {spec?.info.title ?? "API del restaurante"}
              </h1>
              <p className="mt-2 max-w-3xl text-sm text-muted-foreground">
                {spec?.info.description ?? "Cargando contratos actuales de la aplicación…"}
              </p>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={reload} disabled={loading}>
                <RefreshCw className="size-4" /> Actualizar
              </Button>
              <Button variant="outline" size="sm" onClick={download} disabled={!spec}>
                <Download className="size-4" /> Descargar JSON
              </Button>
            </div>
          </div>
          {spec && (
            <div className="mt-5 grid gap-3 border-t border-border pt-4 sm:grid-cols-3">
              <div className="flex items-center gap-3 text-sm">
                <Route className="size-4 text-primary" />
                <span>
                  <strong>{counts.routes}</strong> rutas
                </span>
              </div>
              <div className="flex items-center gap-3 text-sm">
                <FileJson2 className="size-4 text-primary" />
                <span>
                  <strong>{counts.operations}</strong> operaciones
                </span>
              </div>
              <div className="flex items-center gap-3 text-sm">
                <ShieldCheck className="size-4 text-primary" />
                <span>
                  <strong>{counts.groups}</strong> grupos
                </span>
              </div>
            </div>
          )}
        </div>
        {error && (
          <div
            role="alert"
            className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive"
          >
            {error}
          </div>
        )}
        <div className="min-h-96 overflow-hidden rounded-2xl border border-border bg-white p-2 shadow-sm sm:p-5">
          {loading && (
            <p className="p-5 text-sm text-muted-foreground">
              Cargando rutas y contratos actuales…
            </p>
          )}
          <div ref={containerRef} id="swagger-ui-container" />
        </div>
      </main>
    </>
  );
}
