"use client";

import { useState } from "react";
import type { MenuProduct, OrderSummary, TableItem } from "@/lib/services/sales/tables.service";

export function useOrderUiState() {
  // Estados y funciones auxiliares para Cobro Directo con Yape
  const [yapeOperationCode, setYapeOperationCode] = useState<string>("");
  const [waiterYapeProofImage, setWaiterYapeProofImage] = useState<string>("");
  const [counterYapeProofImage, setCounterYapeProofImage] = useState<string>("");
  // Simulación de lectura de tarjeta en caja (hasta contar con el lector NFC/POS real)
  const [counterSimulatingCard, setCounterSimulatingCard] = useState<boolean>(false);
  const [counterCardSimStep, setCounterCardSimStep] = useState<"idle" | "reading" | "approved">(
    "idle",
  );
  // ---------------------------------------------------------------------------
  // ESTADO MODAL COMANDA (TOMAR / EDITAR PEDIDO)
  // ---------------------------------------------------------------------------
  const [orderModalOpen, setOrderModalOpen] = useState<boolean>(false);
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const [editingOrderId, setEditingOrderId] = useState<number | null>(null);
  const [selectedTable, setSelectedTable] = useState<TableItem | null>(null);
  const [additionalTables, setAdditionalTables] = useState<number[]>([]);
  const [isTakeaway, setIsTakeaway] = useState<boolean>(false);
  const [tableNote, setTableNote] = useState<string>("");
  const [selectedCategory, setSelectedCategory] = useState<string>("todos");
  const [productSearch, setProductSearch] = useState<string>("");
  const [orderItems, setOrderItems] = useState<
    Array<{
      productId: number;
      name: string;
      unitPrice: number;
      quantity: number;
      notes: string;
      itemStatus?: string;
    }>
  >([]);
  const [savingOrder, setSavingOrder] = useState<boolean>(false);
  /** Al editar: unidades de cada producto que la comanda ya descontó del stock. */
  const [reservedProductQty, setReservedProductQty] = useState<Record<number, number>>({});
  // Modal para agregar observación a un plato de la comanda
  const [notesModalOpen, setNotesModalOpen] = useState<boolean>(false);
  const [noteIndex, setNoteIndex] = useState<number | null>(null);
  const [noteText, setNoteText] = useState<string>("");
  // Modal para selección automática de temperatura de bebida (Helada / Sin helar)
  const [drinkTempModalOpen, setDrinkTempModalOpen] = useState<boolean>(false);
  const [pendingDrinkProduct, setPendingDrinkProduct] = useState<MenuProduct | null>(null);
  const [drinkExtraNotes, setDrinkExtraNotes] = useState<string>("");
  // ---------------------------------------------------------------------------
  // ESTADO MODAL CANCELACIÓN DE COMANDA (AUDITORÍA & LIBERACIÓN)
  // ---------------------------------------------------------------------------
  const [cancelModalOpen, setCancelModalOpen] = useState<boolean>(false);
  const [orderToCancel, setOrderToCancel] = useState<OrderSummary | null>(null);
  const [cancelReason, setCancelReason] = useState<string>("");
  const [cancelUser, setCancelUser] = useState<string>("Mozo Salón");
  const [cancellingOrder, setCancellingOrder] = useState<boolean>(false);
  // ---------------------------------------------------------------------------
  // ESTADO MODAL VISTA DETALLADA DE COMANDA (CONSULTA DE CONSUMO EN CUALQUIER MOMENTO)
  // ---------------------------------------------------------------------------
  const [viewOrderModal, setViewOrderModal] = useState<{
    open: boolean;
    order: OrderSummary | null;
    tableName?: string;
  }>({
    open: false,
    order: null,
    tableName: "",
  });
  return {
    yapeOperationCode,
    setYapeOperationCode,
    waiterYapeProofImage,
    setWaiterYapeProofImage,
    counterYapeProofImage,
    setCounterYapeProofImage,
    counterSimulatingCard,
    setCounterSimulatingCard,
    counterCardSimStep,
    setCounterCardSimStep,
    orderModalOpen,
    setOrderModalOpen,
    isEditing,
    setIsEditing,
    editingOrderId,
    setEditingOrderId,
    selectedTable,
    setSelectedTable,
    additionalTables,
    setAdditionalTables,
    isTakeaway,
    setIsTakeaway,
    tableNote,
    setTableNote,
    selectedCategory,
    setSelectedCategory,
    productSearch,
    setProductSearch,
    orderItems,
    setOrderItems,
    savingOrder,
    setSavingOrder,
    reservedProductQty,
    setReservedProductQty,
    notesModalOpen,
    setNotesModalOpen,
    noteIndex,
    setNoteIndex,
    noteText,
    setNoteText,
    drinkTempModalOpen,
    setDrinkTempModalOpen,
    pendingDrinkProduct,
    setPendingDrinkProduct,
    drinkExtraNotes,
    setDrinkExtraNotes,
    cancelModalOpen,
    setCancelModalOpen,
    orderToCancel,
    setOrderToCancel,
    cancelReason,
    setCancelReason,
    cancelUser,
    setCancelUser,
    cancellingOrder,
    setCancellingOrder,
    viewOrderModal,
    setViewOrderModal,
  };
}
