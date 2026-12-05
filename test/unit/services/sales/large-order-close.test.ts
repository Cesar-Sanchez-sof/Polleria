import { describe, expect, it } from "vitest";
import { calculateRoundedSaleTotal } from "@/lib/services/sales/sales.service";

describe("cierre de comandas grandes", () => {
  it("calcula el total de PED-23029459 con sus 32 líneas sin perder centavos", () => {
    const lineSubtotals = [21.9, ...Array.from({ length: 31 }, () => 43.8)];

    expect(lineSubtotals).toHaveLength(32);
    expect(calculateRoundedSaleTotal(lineSubtotals)).toBe(1379.7);
  });
});
