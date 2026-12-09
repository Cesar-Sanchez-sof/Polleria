"use client";

import { useState } from "react";
import {
  type CashDenominations,
  type CashRegisterStatus,
  type CloseCashAudit,
  INITIAL_DENOMINATIONS,
} from "@/lib/services/sales/cash-register.service";
import type { OrderSummary } from "@/lib/services/sales/tables.service";

export function useCashierState() {
  // ---------------------------------------------------------------------------
  // ESTADO CAJA Y COBRO EN VENTANILLA
  // ---------------------------------------------------------------------------
  const [orderToCharge, setOrderToCharge] = useState<OrderSummary | null>(null);
  const [invoiceQuantities, setInvoiceQuantities] = useState<Record<number, number>>({});
  const [counterReceiptNumber, setCounterReceiptNumber] = useState<1 | 2>(1);
  const [paymentSource, setPaymentSource] = useState<string>("");
  const [paymentMethod, setPaymentMethod] = useState<"efectivo" | "yape" | "pos" | "mixto">(
    "efectivo",
  );
  const [amountGiven, setAmountGiven] = useState<string>("");
  // Partes de pago dinámicas para Pagar en Partes (Caja Ventanilla)
  const [paymentParts, setPaymentParts] = useState<
    Array<{
      id: string;
      paymentTypeId: number;
      amount: string;
      cashGiven?: string;
    }>
  >([
    { id: "p-1", paymentTypeId: 1, amount: "" },
    { id: "p-2", paymentTypeId: 2, amount: "" },
  ]);
  const [voucherModalOpen, setVoucherModalOpen] = useState<boolean>(false);
  const [voucherType, setVoucherType] = useState<"Boleta" | "Factura">("Boleta");
  const [customerDoc, setCustomerDoc] = useState<string>("");
  const [customerName, setCustomerName] = useState<string>("");
  const [customerPhone, setCustomerPhone] = useState<string>("");
  const [processingSale, setProcessingSale] = useState<boolean>(false);
  // ---------------------------------------------------------------------------
  // ESTADO APERTURA Y CIERRE DE CAJA
  // ---------------------------------------------------------------------------
  const [cashSessionState, setCashSessionState] = useState<CashRegisterStatus>({
    isOpened: false,
    register: null,
    activeSession: null,
  });
  /** false hasta que termina la primera consulta del estado de caja (evita mostrar "cerrada" mientras carga). */
  const [cashChecked, setCashChecked] = useState<boolean>(false);
  const [openCashModal, setOpenCashModal] = useState<boolean>(false);
  const [closeCashModal, setCloseCashModal] = useState<boolean>(false);
  const [initialCashInput, setInitialCashInput] = useState<string>("100.00");
  const [openNotesInput, setOpenNotesInput] = useState<string>("");
  const [countedCashInput, setCountedCashInput] = useState<string>("");
  const [closeNotesInput, setCloseNotesInput] = useState<string>("");
  const [savingCashSession, setSavingCashSession] = useState<boolean>(false);
  const [lastClosedAudit, setLastClosedAudit] = useState<CloseCashAudit | null>(null);
  const [auditModalOpen, setAuditModalOpen] = useState<boolean>(false);
  // Estados Arqueo detallado de Billetes y Monedas
  const [openDenominations, setOpenDenominations] =
    useState<CashDenominations>(INITIAL_DENOMINATIONS);
  const [closeDenominations, setCloseDenominations] =
    useState<CashDenominations>(INITIAL_DENOMINATIONS);
  // Estados para Registro de Salida de Dinero / Emergencia (Egreso de Caja)
  const [expenseModalOpen, setExpenseModalOpen] = useState<boolean>(false);
  const [expenseAmount, setExpenseAmount] = useState<string>("");
  const [expenseReason, setExpenseReason] = useState<string>("");
  const [savingExpense, setSavingExpense] = useState<boolean>(false);
  return {
    orderToCharge,
    setOrderToCharge,
    invoiceQuantities,
    setInvoiceQuantities,
    counterReceiptNumber,
    setCounterReceiptNumber,
    paymentSource,
    setPaymentSource,
    paymentMethod,
    setPaymentMethod,
    amountGiven,
    setAmountGiven,
    paymentParts,
    setPaymentParts,
    voucherModalOpen,
    setVoucherModalOpen,
    voucherType,
    setVoucherType,
    customerDoc,
    setCustomerDoc,
    customerName,
    setCustomerName,
    customerPhone,
    setCustomerPhone,
    processingSale,
    setProcessingSale,
    cashSessionState,
    setCashSessionState,
    cashChecked,
    setCashChecked,
    openCashModal,
    setOpenCashModal,
    closeCashModal,
    setCloseCashModal,
    initialCashInput,
    setInitialCashInput,
    openNotesInput,
    setOpenNotesInput,
    countedCashInput,
    setCountedCashInput,
    closeNotesInput,
    setCloseNotesInput,
    savingCashSession,
    setSavingCashSession,
    lastClosedAudit,
    setLastClosedAudit,
    auditModalOpen,
    setAuditModalOpen,
    openDenominations,
    setOpenDenominations,
    closeDenominations,
    setCloseDenominations,
    expenseModalOpen,
    setExpenseModalOpen,
    expenseAmount,
    setExpenseAmount,
    expenseReason,
    setExpenseReason,
    savingExpense,
    setSavingExpense,
  };
}
