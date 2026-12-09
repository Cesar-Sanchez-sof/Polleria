"use client";

import { useState } from "react";
import type { OrderSummary } from "@/lib/services/sales/tables.service";

export function useWaiterPaymentState() {
  // ---------------------------------------------------------------------------
  // ESTADO COBRO MÓVIL / MOZO (COBRO CON CELULAR / TAP TO PAY / YAPE / PARTES)
  // ---------------------------------------------------------------------------
  const [waiterPaymentModalOpen, setWaiterPaymentModalOpen] = useState<boolean>(false);
  const [waiterPaymentOrder, setWaiterPaymentOrder] = useState<OrderSummary | null>(null);
  const [waiterPaymentMethod, setWaiterPaymentMethod] = useState<
    "efectivo" | "yape" | "pos" | "mixto"
  >("pos");
  const [waiterPaymentParts, setWaiterPaymentParts] = useState<
    Array<{
      id: string;
      paymentTypeId: number;
      amount: string;
      cashGiven?: string;
    }>
  >([
    { id: "pm-1", paymentTypeId: 1, amount: "" },
    { id: "pm-2", paymentTypeId: 2, amount: "" },
  ]);
  const [waiterAmountGiven, setWaiterAmountGiven] = useState<string>("");
  const [processingWaiterPayment, setProcessingWaiterPayment] = useState<boolean>(false);
  const [tapToPayDetected, setTapToPayDetected] = useState<boolean>(false);
  const [simulatingCard, setSimulatingCard] = useState<boolean>(false);
  const [cardSimStep, setCardSimStep] = useState<"idle" | "reading" | "approved">("idle");
  const [waiterVoucherType, setWaiterVoucherType] = useState<"Boleta" | "Factura">("Boleta");
  const [waiterCustomerDoc, setWaiterCustomerDoc] = useState<string>("");
  const [waiterCustomerName, setWaiterCustomerName] = useState<string>("");
  return {
    waiterPaymentModalOpen,
    setWaiterPaymentModalOpen,
    waiterPaymentOrder,
    setWaiterPaymentOrder,
    waiterPaymentMethod,
    setWaiterPaymentMethod,
    waiterPaymentParts,
    setWaiterPaymentParts,
    waiterAmountGiven,
    setWaiterAmountGiven,
    processingWaiterPayment,
    setProcessingWaiterPayment,
    tapToPayDetected,
    setTapToPayDetected,
    simulatingCard,
    setSimulatingCard,
    cardSimStep,
    setCardSimStep,
    waiterVoucherType,
    setWaiterVoucherType,
    waiterCustomerDoc,
    setWaiterCustomerDoc,
    waiterCustomerName,
    setWaiterCustomerName,
  };
}
