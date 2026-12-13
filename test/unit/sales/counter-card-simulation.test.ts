import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({
  registerSale: vi.fn(),
  toastError: vi.fn(),
  toastSuccess: vi.fn(),
  toastWarning: vi.fn(),
}));

vi.mock("sonner", () => ({
  toast: {
    error: m.toastError,
    success: m.toastSuccess,
    warning: m.toastWarning,
    info: vi.fn(),
  },
}));

vi.mock("@/lib/services/sales/tables.service", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/services/sales/tables.service")>()),
  registerSale: m.registerSale,
}));

import { createSalesManagementActions } from "@/app/sales/_shared/controller/salesManagementActions";

type Overrides = Record<string, unknown>;

/** Estado/selectores simulados: lo no indicado es una función espía vacía. */
function fakeBag(overrides: Overrides) {
  return new Proxy(overrides, {
    get: (target, key: string) => (key in target ? target[key] : vi.fn()),
  });
}

function buildActions(stateOverrides: Overrides = {}) {
  const setCounterSimulatingCard = vi.fn();
  const setCounterCardSimStep = vi.fn();
  const setOpenCashModal = vi.fn();
  const state = fakeBag({
    cashSessionState: { isOpened: true, activeSession: { id: 7 } },
    orderToCharge: { id: 5, items: [] },
    voucherType: "Boleta",
    customerDoc: "",
    customerName: "",
    customerPhone: "",
    paymentMethod: "pos",
    paymentTypes: [
      { id: 1, name: "Efectivo" },
      { id: 3, name: "Tarjeta POS" },
    ],
    counterSimulatingCard: false,
    processingSale: false,
    amountGiven: "",
    setCounterSimulatingCard,
    setCounterCardSimStep,
    setOpenCashModal,
    ...stateOverrides,
  });
  const selectors = fakeBag({
    selectedCounterItems: [{ id: 11, quantity: 2 }],
    counterPaymentTotal: 40,
  });
  const actions = createSalesManagementActions(state as never, selectors as never);
  return { actions, setCounterSimulatingCard, setCounterCardSimStep, setOpenCashModal };
}

describe("simulación de lectura de tarjeta en caja", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    m.registerSale.mockReset();
    m.toastError.mockReset();
    m.toastSuccess.mockReset();
    m.toastWarning.mockReset();
    m.registerSale.mockResolvedValue({
      message: "Venta registrada",
      invoice: { id: 1 },
      remainingItems: [],
    });
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("simula la lectura (leyendo → aprobado → reposo) y luego emite el comprobante con POS", async () => {
    const { actions, setCounterCardSimStep, setCounterSimulatingCard } = buildActions();

    const run = actions.handleSimulateCounterCardPayment();
    await vi.runAllTimersAsync();
    await run;

    expect(setCounterCardSimStep.mock.calls.map(([step]) => step)).toEqual([
      "reading",
      "approved",
      "idle",
    ]);
    expect(setCounterSimulatingCard.mock.calls.map(([value]) => value)).toEqual([true, false]);
    expect(m.registerSale).toHaveBeenCalledTimes(1);
    expect(m.registerSale).toHaveBeenCalledWith(
      expect.objectContaining({
        orderId: 5,
        cashSessionId: 7,
        paymentTypeId: 3,
        amountReceived: 40,
        gateway: { provider: "pos_fisico", mode: "tap_to_pay" },
      }),
    );
  });

  it("no simula ni cobra si la caja está cerrada y abre el modal de apertura", async () => {
    const { actions, setCounterCardSimStep, setOpenCashModal } = buildActions({
      cashSessionState: { isOpened: false, activeSession: null },
    });

    await actions.handleSimulateCounterCardPayment();

    expect(setCounterCardSimStep).not.toHaveBeenCalled();
    expect(setOpenCashModal).toHaveBeenCalledWith(true);
    expect(m.registerSale).not.toHaveBeenCalled();
    expect(m.toastSuccess).not.toHaveBeenCalled();
  });

  it("no simula si no hay una comanda seleccionada", async () => {
    const { actions, setCounterCardSimStep } = buildActions({ orderToCharge: null });

    await actions.handleSimulateCounterCardPayment();

    expect(setCounterCardSimStep).not.toHaveBeenCalled();
    expect(m.registerSale).not.toHaveBeenCalled();
    expect(m.toastWarning).toHaveBeenCalledWith("Selecciona una comanda a cobrar.");
  });

  it("ignora un segundo clic mientras ya hay una simulación en curso", async () => {
    const { actions, setCounterSimulatingCard } = buildActions({ counterSimulatingCard: true });

    await actions.handleSimulateCounterCardPayment();

    expect(setCounterSimulatingCard).not.toHaveBeenCalled();
    expect(m.registerSale).not.toHaveBeenCalled();
  });

  it("restablece el botón aunque el cobro falle", async () => {
    m.registerSale.mockRejectedValueOnce(new Error("Sin conexión"));
    const { actions, setCounterCardSimStep, setCounterSimulatingCard } = buildActions();

    const run = actions.handleSimulateCounterCardPayment();
    await vi.runAllTimersAsync();
    await run;

    expect(setCounterCardSimStep).toHaveBeenLastCalledWith("idle");
    expect(setCounterSimulatingCard).toHaveBeenLastCalledWith(false);
    expect(m.toastError).toHaveBeenCalled();
  });
});
