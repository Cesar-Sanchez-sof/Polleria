import { promises as fs } from "fs";
import jsyaml from "js-yaml";
import { NextResponse } from "next/server";
import type { OpenAPIV3 } from "openapi-types";
import path from "path";
import { enrichOperations, extractPermissions } from "./enrich";
import { swaggerDefinition } from "./swaggerConfig";

const permissionsByOperation = new Map<string, string[]>();

/**
 * Scan the app/api directory (excluding openapi) and parse JSDoc @openapi blocks
 * plus minimal OpenAPI path objects for any file that exports an HTTP handler.
 */
async function addDiscoveredPaths(spec: OpenAPIV3.Document) {
  const apiRoot = path.resolve(process.cwd(), "app", "api");

  async function walk(dir: string) {
    const entries = await fs.readdir(dir, { withFileTypes: true });
    for (const entry of entries) {
      const fullPath = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        if (entry.name === "openapi") continue;
        await walk(fullPath);
      } else if (
        entry.isFile() &&
        entry.name.endsWith(".ts") &&
        !entry.name.includes(".test.") &&
        !entry.name.includes(".spec.")
      ) {
        let urlPath = "/" + path.relative(apiRoot, fullPath).replace(/\\/g, "/");
        urlPath = urlPath.replace(/\/route\.ts$/i, "").replace(/\/index\.ts$/i, "");
        if (!urlPath.startsWith("/api")) urlPath = "/api" + urlPath;
        urlPath = urlPath.replace(/\/+$/, "");
        // Next.js dynamic segments `[id]` are OpenAPI path templates `{id}`.
        urlPath = urlPath.replace(/\[([^\]]+)\]/g, "{$1}");
        const content = await fs.readFile(fullPath, "utf8");

        // 1. Extraer bloques @openapi escritos a mano
        const openapiMatches = content.match(/\/\*\*[\s\S]*?@openapi([\s\S]*?)\*\//g);
        if (openapiMatches) {
          for (const m of openapiMatches) {
            const rawYaml = m
              .replace(/\/\*\*[\s\S]*?@openapi/, "")
              .replace(/\*\/$/, "")
              .replace(/^\s*\*\s?/gm, "");
            try {
              const parsed = jsyaml.load(rawYaml) as Record<string, unknown>;
              if (parsed && typeof parsed === "object") {
                for (const [pathKey, pathVal] of Object.entries(parsed)) {
                  spec.paths = spec.paths ?? {};
                  spec.paths[pathKey] = {
                    ...(spec.paths[pathKey] ?? {}),
                    ...(pathVal as OpenAPIV3.PathItemObject),
                  };
                }
              }
            } catch {
              // ignore invalid yaml in comment
            }
          }
        }

        // 2. Extraer métodos exportados
        const methods: string[] = [];
        if (/export\s+(?:const|async\s+function|function)\s+GET\b/.test(content))
          methods.push("get");
        if (/export\s+(?:const|async\s+function|function)\s+POST\b/.test(content))
          methods.push("post");
        if (/export\s+(?:const|async\s+function|function)\s+PUT\b/.test(content))
          methods.push("put");
        if (/export\s+(?:const|async\s+function|function)\s+PATCH\b/.test(content))
          methods.push("patch");
        if (/export\s+(?:const|async\s+function|function)\s+DELETE\b/.test(content))
          methods.push("delete");
        if (methods.length === 0) continue;

        spec.paths = spec.paths ?? {};
        const pathItem = (spec.paths[urlPath] ?? {}) as Record<string, unknown>;
        spec.paths[urlPath] = pathItem as OpenAPIV3.PathItemObject;
        const operationBase = urlPath
          .replace(/[^A-Za-z0-9]+(.)/g, (_, c: string) => c.toUpperCase())
          .replace(/[^A-Za-z0-9]/g, "");

        for (const [method, perms] of Object.entries(extractPermissions(content))) {
          permissionsByOperation.set(method + " " + urlPath, perms);
        }

        for (const m of methods) {
          if (!pathItem[m]) {
            pathItem[m] = {
              summary: "Auto-generated endpoint",
              operationId: `${m}${operationBase}`,
              responses: { "200": { description: "Successful response" } },
            };
          }
        }
      }
    }
  }

  await walk(apiRoot);
}

let cachedSpecPromise: Promise<OpenAPIV3.Document> | null = null;

async function buildOpenApiSpec(): Promise<OpenAPIV3.Document> {
  const spec = JSON.parse(JSON.stringify(swaggerDefinition)) as OpenAPIV3.Document;
  spec.components = spec.components ?? {};
  spec.components.schemas = {
    ...(spec.components.schemas ?? {}),
    AccountingPeriod: {
      type: "object",
      properties: {
        id: { type: "integer" },
        startDate: { type: "string", format: "date" },
        endDate: { type: "string", format: "date" },
        status: { type: "string", enum: ["OPEN", "CLOSED"] },
      },
      required: ["id", "startDate", "endDate", "status"],
    },
    NewAccountingPeriod: {
      type: "object",
      properties: {
        startDate: { type: "string", format: "date" },
        endDate: { type: "string", format: "date" },
      },
      required: ["startDate", "endDate"],
    },
  };
  permissionsByOperation.clear();
  await addDiscoveredPaths(spec);
  enrichOperations(spec, permissionsByOperation);
  return spec;
}

export const GET = async () => {
  if (process.env.NODE_ENV !== "production") {
    return NextResponse.json(await buildOpenApiSpec(), {
      headers: { "Cache-Control": "no-store" },
    });
  }
  if (!cachedSpecPromise) {
    cachedSpecPromise = buildOpenApiSpec().catch((err) => {
      cachedSpecPromise = null;
      throw err;
    });
  }
  return NextResponse.json(await cachedSpecPromise, { headers: { "Cache-Control": "no-store" } });
};
