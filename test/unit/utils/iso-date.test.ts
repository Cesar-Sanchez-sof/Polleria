import { describe, expect, it } from "vitest";
import { formatIsoShortEs, isoToLocalDate, localDateToIso } from "@/lib/utils/iso-date";

describe("isoToLocalDate / localDateToIso", () => {
  it("convierte ida y vuelta sin correr el día", () => {
    for (const iso of ["2026-12-10", "2026-01-01", "2024-02-29", "1990-07-15"]) {
      const date = isoToLocalDate(iso);
      expect(date).toBeDefined();
      expect(localDateToIso(date!)).toBe(iso);
    }
  });

  it("rechaza fechas inexistentes o con formato inválido", () => {
    expect(isoToLocalDate("2026-02-31")).toBeUndefined();
    expect(isoToLocalDate("2025-02-29")).toBeUndefined();
    expect(isoToLocalDate("10/12/2026")).toBeUndefined();
    expect(isoToLocalDate("")).toBeUndefined();
  });
});

describe("formatIsoShortEs", () => {
  it("muestra día, mes abreviado y año", () => {
    const text = formatIsoShortEs("2026-12-10");
    expect(text.startsWith("10")).toBe(true);
    expect(text).toContain("2026");
  });

  it("devuelve vacío para una fecha inválida", () => {
    expect(formatIsoShortEs("no-es-fecha")).toBe("");
  });
});

import { displayToIso, isoToDisplay, maskDisplayDate } from "@/lib/utils/iso-date";

describe("formato DD/MM/AAAA", () => {
  it("isoToDisplay convierte a día/mes/año", () => {
    expect(isoToDisplay("2026-12-05")).toBe("05/12/2026");
    expect(isoToDisplay("")).toBe("");
  });

  it("maskDisplayDate agrega las barras al escribir y ignora lo que no son dígitos", () => {
    expect(maskDisplayDate("1")).toBe("1");
    expect(maskDisplayDate("101")).toBe("10/1");
    expect(maskDisplayDate("10122026")).toBe("10/12/2026");
    expect(maskDisplayDate("10/12/2026999")).toBe("10/12/2026");
    expect(maskDisplayDate("ab1c0")).toBe("10");
  });

  it("displayToIso acepta fechas reales y rechaza incompletas o inexistentes", () => {
    expect(displayToIso("10/12/2026")).toBe("2026-12-10");
    expect(displayToIso("29/02/2024")).toBe("2024-02-29");
    expect(displayToIso("31/02/2026")).toBeUndefined();
    expect(displayToIso("10/12/26")).toBeUndefined();
  });
});
