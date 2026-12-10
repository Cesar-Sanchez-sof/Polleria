import { describe, expect, it } from "vitest";
import {
  DRINK_REMINDER_AFTER_MS,
  DRINK_REMINDER_REPEAT_MS,
  OWN_ORDERS_STORAGE_KEY,
  findDrinkReminders,
  isOwnOrder,
  rememberOwnOrder,
} from "@/lib/utils/waiter-alerts";

function fakeStorage(initial: Record<string, string> = {}) {
  const data = { ...initial };
  return {
    getItem: (k: string) => data[k] ?? null,
    setItem: (k: string, v: string) => {
      data[k] = v;
    },
  };
}

describe("pedidos propios del mozo", () => {
  it("reconoce solo los pedidos que este dispositivo creó", () => {
    const storage = fakeStorage();
    rememberOwnOrder(storage, 10);
    expect(isOwnOrder(storage, 10)).toBe(true);
    expect(isOwnOrder(storage, 11)).toBe(false);
  });

  it("descarta pedidos con más de 24 horas", () => {
    const storage = fakeStorage();
    const now = Date.now();
    rememberOwnOrder(storage, 10, now - 25 * 60 * 60 * 1000);
    expect(isOwnOrder(storage, 10, now)).toBe(false);
  });

  it("tolera datos corruptos en el almacenamiento", () => {
    const storage = fakeStorage({ [OWN_ORDERS_STORAGE_KEY]: "{no-json" });
    expect(isOwnOrder(storage, 1)).toBe(false);
    expect(() => rememberOwnOrder(storage, 1)).not.toThrow();
    expect(isOwnOrder(storage, 1)).toBe(true);
  });
});

describe("recordatorio de bebidas sin entregar", () => {
  const now = Date.parse("2026-12-09T20:00:00Z");
  const order = (overrides: Partial<Parameters<typeof findDrinkReminders>[0][number]> = {}) => ({
    id: 1,
    status: "Received",
    orderedAt: new Date(now - DRINK_REMINDER_AFTER_MS - 1000).toISOString(),
    items: [
      { id: 100, name: "Inca Kola 500ml", itemStatus: "Pending" },
      { id: 101, name: "Pollo a la brasa", itemStatus: "Pending" },
    ],
    ...overrides,
  });
  const own = () => true;

  it("recuerda solo las bebidas (no los platos) pasado el tiempo de espera", () => {
    expect(findDrinkReminders([order()], own, now, new Map())).toEqual([100]);
  });

  it("no recuerda antes de cumplirse el tiempo de espera", () => {
    const recent = order({ orderedAt: new Date(now - 1000).toISOString() });
    expect(findDrinkReminders([recent], own, now, new Map())).toEqual([]);
  });

  it("no recuerda bebidas ya entregadas ni pedidos de otros mozos", () => {
    const delivered = order({ items: [{ id: 100, name: "Inca Kola", itemStatus: "Delivered" }] });
    expect(findDrinkReminders([delivered], own, now, new Map())).toEqual([]);
    expect(findDrinkReminders([order()], () => false, now, new Map())).toEqual([]);
  });

  it("repite el recordatorio solo cada intervalo", () => {
    const justReminded = new Map([[100, now - 1000]]);
    expect(findDrinkReminders([order()], own, now, justReminded)).toEqual([]);
    const longAgo = new Map([[100, now - DRINK_REMINDER_REPEAT_MS]]);
    expect(findDrinkReminders([order()], own, now, longAgo)).toEqual([100]);
  });

  it("ignora pedidos cerrados o cancelados", () => {
    expect(findDrinkReminders([order({ status: "Closed" })], own, now, new Map())).toEqual([]);
  });
});
