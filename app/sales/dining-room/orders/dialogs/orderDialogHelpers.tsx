import { CheckCircle2, CreditCard, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { formatCurrency } from "@/lib/services/sales/tables.service";

export function getOrderDialogTitle(
  isEditing: boolean,
  isTakeaway: boolean,
  tableNumber?: number,
): string {
  if (isEditing) return "Modificar Comanda Activa";
  if (isTakeaway) return "Nuevo Pedido Para Llevar (Ventanilla)";
  return `Comanda de Salón — Mesa ${tableNumber}`;
}

export function getItemNoteBadgeClass(notes: string): string {
  const lower = notes.toLowerCase();
  if (lower.includes("helada")) {
    return "bg-blue-100 text-blue-800 border border-blue-200";
  }
  if (lower.includes("sin helar")) {
    return "bg-amber-100 text-amber-800 border border-amber-200";
  }
  return "text-amber-700 bg-amber-50";
}

export const ORDER_STATUS_BADGE_CLASSES: Record<string, string> = {
  Served: "bg-cyan-600 text-white",
  Ready: "bg-purple-600 text-white",
  Preparing: "bg-amber-500 text-white",
};

export const ORDER_STATUS_LABELS: Record<string, string> = {
  Served: "Servido",
  Ready: "Listo para servir",
  Preparing: "En Preparación",
};

export const CARD_SIM_BUTTON_CLASSES: Record<string, string> = {
  reading: "bg-amber-500 text-white animate-pulse",
  approved: "bg-emerald-600 text-white",
};

export function renderCardSimContent(cardSimStep: string, total: number) {
  if (cardSimStep === "reading") {
    return (
      <>
        <Loader2 className="w-4 h-4 animate-spin text-white" />
        <span>Leyendo Chip... Conectando con Pasarela...</span>
      </>
    );
  }
  if (cardSimStep === "approved") {
    return (
      <>
        <CheckCircle2 className="w-4 h-4 text-white" />
        <span>¡Cobro Aprobado! Finalizando venta...</span>
      </>
    );
  }
  return (
    <>
      <CreditCard className="w-4 h-4 text-white" />
      <span>💳 Simular Lectura de Tarjeta y Cobrar ({formatCurrency(total)})</span>
    </>
  );
}

export function renderWaiterMixedBadge(isExact: boolean, difference: number) {
  if (isExact) {
    return (
      <Badge className="bg-emerald-600 text-white font-bold text-[10px]">✓ 100% Cubierto</Badge>
    );
  }
  if (difference > 0) {
    return (
      <Badge className="bg-amber-600 text-white font-bold text-[10px]">
        Falta: S/ {difference.toFixed(2)}
      </Badge>
    );
  }
  return (
    <Badge className="bg-rose-600 text-white font-bold text-[10px]">
      Excede: S/ {Math.abs(difference).toFixed(2)}
    </Badge>
  );
}
