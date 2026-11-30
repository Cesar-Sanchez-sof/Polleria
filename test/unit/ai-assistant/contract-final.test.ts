import { describe, expect, it } from "vitest";
import { parseQueryResponse } from "@/lib/ai-assistant/contract";
import { toAssistantReply } from "@/lib/ai-assistant/presentation";

/**
 * Compatibilidad con la versión final de ai-service (configuración consolidada + AI_ROBUST).
 * Formas copiadas de respuestas reales del entorno local (2026-11-30) con cifras, SQL y trazas FICTICIAS.
 */
const METRICA = {
  "id_traza": "traza-metrica-0001",
  "estado": "respondida",
  "texto": "Utilidad bruta (octubre de 2026): -S/ 100.00.",
  "cifras": [
    {
      "marcador": "c1",
      "valor": "-100.00",
      "unidad": "PEN",
      "origen": "motor"
    },
    {
      "marcador": "c2",
      "valor": "300.00",
      "unidad": "PEN",
      "origen": "motor"
    },
    {
      "marcador": "c3",
      "valor": "400.00",
      "unidad": "PEN",
      "origen": "motor"
    }
  ],
  "evidencias": [
    {
      "plantilla_sql": "SELECT aa.code FROM journal_entry_detail jed LIMIT %(1)s",
      "parametros": 9,
      "filas": 7,
      "duracion_ms": 0
    }
  ],
  "versiones": {
    "pipeline": "b3-sim",
    "api": "t028-dev",
    "allowlist": "readonly-erp-provisional-2026-10-24b",
    "dataset": "dev-dataset-erp-v2",
    "rag": "hibrido-rrf-milvus-e5-small+lexico",
    "modules": "erp-modules-v1",
    "modules_rag": "local-hibrido-e5+lexico",
    "rag_interprete": "rag-v2.1.1-2026-11-26|v21_familias|local-hibrido-e5+lexico",
    "executor": "postgres-readonly",
    "families": "query-families-v1",
    "sqlgen": "xiyansql:xiyansql_v17_json_v10_balanced_full",
    "prompt": "xiyan-json-v1.0",
    "evidence": "evidence-saldo-v1",
    "llm": "openai:gpt-6-luna"
  },
  "detalle": {
    "tipo": "consulta",
    "cuenta": null,
    "cuenta_nombre": null,
    "titulo": "Utilidad bruta",
    "periodo": {
      "desde": "2026-10-01",
      "hasta": "2026-10-31"
    },
    "etiquetas": [
      {
        "marcador": "c1",
        "etiqueta": "Utilidad bruta = ingresos operativos − costo de ventas"
      },
      {
        "marcador": "c2",
        "etiqueta": "Ingresos operativos (70 − 709 − 74)"
      },
      {
        "marcador": "c3",
        "etiqueta": "Costo de ventas · 69 (debe − haber)"
      }
    ],
    "nota": "Fórmula: Ingresos operativos (70 − 709 − 74) − costo de ventas (69). Asientos registrados; definición del Estado de Resultados del ERP."
  },
  "diagnostico": {
    "etapas": [
      {
        "etapa": "prefiltro",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "interpretacion",
        "estado": "ok",
        "codigo": null,
        "ms": 4287
      },
      {
        "etapa": "plan",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "validacion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 10
      },
      {
        "etapa": "ejecucion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 1685
      },
      {
        "etapa": "calculo",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "explicacion",
        "estado": "ok",
        "codigo": null,
        "ms": 1490
      }
    ],
    "intencion": "consulta_financiera",
    "consulta": "utilidad_bruta",
    "concepto": null,
    "ajuste": null,
    "ruta": "metrica",
    "tablas_rag": [],
    "tablas_prompt": [],
    "reintento": null,
    "sql_previo": null,
    "cuenta": null,
    "periodo": {
      "desde": "2026-10-01",
      "hasta": "2026-10-31"
    },
    "fragmentos_rag": null,
    "fuente_rag": null,
    "indice_rag": null,
    "modelo_sql": null,
    "sql_generado": "SELECT 1",
    "sql_validado": "SELECT 1",
    "motivos_rechazo": [],
    "filas": 3,
    "duracion_total_ms": 1000
  }
} as const;

const COMPUESTA = {
  "id_traza": "traza-compuesta-0001",
  "estado": "respondida",
  "texto": "La diferencia fue S/ 300.00.",
  "cifras": [
    {
      "marcador": "c1",
      "valor": "500.00",
      "unidad": "PEN",
      "origen": "motor"
    },
    {
      "marcador": "c2",
      "valor": "200.00",
      "unidad": "PEN",
      "origen": "motor"
    },
    {
      "marcador": "c3",
      "valor": "300.00",
      "unidad": "PEN",
      "origen": "motor"
    }
  ],
  "evidencias": [],
  "versiones": {
    "pipeline": "b3-sim",
    "api": "t028-dev",
    "allowlist": "readonly-erp-provisional-2026-10-24b",
    "dataset": "dev-dataset-erp-v2",
    "rag": "hibrido-rrf-milvus-e5-small+lexico",
    "modules": "erp-modules-v1",
    "modules_rag": "local-hibrido-e5+lexico",
    "rag_interprete": "rag-v2.1.1-2026-11-26|v21_familias|local-hibrido-e5+lexico",
    "executor": "postgres-readonly",
    "families": "query-families-v1",
    "sqlgen": "xiyansql:xiyansql_v17_json_v10_balanced_full",
    "prompt": "xiyan-json-v1.0",
    "evidence": "evidence-saldo-v1",
    "llm": "openai:gpt-6-luna"
  },
  "detalle": {
    "tipo": "consulta",
    "cuenta": null,
    "cuenta_nombre": null,
    "titulo": "Consulta compuesta",
    "periodo": {
      "desde": "2026-10-01",
      "hasta": "2026-10-31"
    },
    "etiquetas": [
      {
        "marcador": "c1",
        "etiqueta": "Cuánto se facturó en ventas (octubre de 2026)"
      },
      {
        "marcador": "c2",
        "etiqueta": "Cuánto se compró con comprobante (octubre de 2026)"
      },
      {
        "marcador": "c3",
        "etiqueta": "Diferencia entre ventas facturadas y compras facturadas"
      }
    ],
    "nota": "Fórmulas: Diferencia entre ventas facturadas y compras facturadas: a − b."
  },
  "diagnostico": {
    "etapas": [
      {
        "etapa": "prefiltro",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "interpretacion",
        "estado": "ok",
        "codigo": null,
        "ms": 5936
      },
      {
        "etapa": "prefiltro",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "interpretacion",
        "estado": "ok",
        "codigo": null,
        "ms": 3409
      },
      {
        "etapa": "plan",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "recuperacion",
        "estado": "ok",
        "codigo": null,
        "ms": 63
      },
      {
        "etapa": "generacion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 3739
      },
      {
        "etapa": "validacion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 4
      },
      {
        "etapa": "ejecucion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 1283
      },
      {
        "etapa": "calculo",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "prefiltro",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "interpretacion",
        "estado": "ok",
        "codigo": null,
        "ms": 3797
      },
      {
        "etapa": "plan",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "recuperacion",
        "estado": "ok",
        "codigo": null,
        "ms": 91
      },
      {
        "etapa": "generacion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 6780
      },
      {
        "etapa": "validacion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 5
      },
      {
        "etapa": "ejecucion_sql",
        "estado": "ok",
        "codigo": null,
        "ms": 1490
      },
      {
        "etapa": "calculo",
        "estado": "ok",
        "codigo": null,
        "ms": 0
      },
      {
        "etapa": "explicacion",
        "estado": "ok",
        "codigo": null,
        "ms": 1482
      }
    ],
    "intencion": "consulta_financiera",
    "consulta": "compuesta_combinacion",
    "concepto": null,
    "ajuste": null,
    "ruta": null,
    "tablas_rag": [],
    "tablas_prompt": [],
    "reintento": null,
    "sql_previo": null,
    "cuenta": null,
    "periodo": {
      "desde": "2026-10-01",
      "hasta": "2026-10-31"
    },
    "fragmentos_rag": null,
    "fuente_rag": null,
    "indice_rag": null,
    "modelo_sql": null,
    "sql_generado": null,
    "sql_validado": null,
    "motivos_rechazo": [],
    "filas": 3,
    "duracion_total_ms": 1000
  }
} as const;

describe("ai-service final: ruta métrica y consultas compuestas", () => {
  it("acepta la traza de diagnóstico con ruta 'metrica' (antes se descartaba la respuesta entera)", () => {
    const parsed = parseQueryResponse(METRICA);
    expect(parsed).not.toBeNull();
    expect(parsed!.diagnostico?.ruta).toBe("metrica");
    expect(parsed!.cifras.map((c) => c.origen)).toEqual(["motor", "motor", "motor"]);
    expect(() => toAssistantReply(parsed!)).not.toThrow();
  });

  it("sin diagnóstico la respuesta de métrica también es válida", () => {
    const { diagnostico: _omit, ...plain } = METRICA;
    expect(parseQueryResponse(plain)).not.toBeNull();
  });

  it("acepta una respuesta compuesta con detalle de cálculo y fórmula", () => {
    const parsed = parseQueryResponse(COMPUESTA);
    expect(parsed).not.toBeNull();
    expect(parsed!.detalle?.titulo).toBe("Consulta compuesta");
    expect(parsed!.detalle?.etiquetas).toHaveLength(3);
    expect(() => toAssistantReply(parsed!)).not.toThrow();
  });

  it("sigue rechazando rutas desconocidas (fallo cerrado)", () => {
    const otra = { ...METRICA, diagnostico: { ...METRICA.diagnostico, ruta: "otra" } };
    expect(parseQueryResponse(otra)).toBeNull();
  });
});
