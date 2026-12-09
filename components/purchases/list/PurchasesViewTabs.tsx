"use client";

import { FileText, Plus, Receipt } from "lucide-react";
import { useRouter } from "next/navigation";
import { type SegmentedTabItem, SegmentedTabs } from "@/components/shared/SegmentedTabs";

export type PurchasesViewKey = "list" | "add" | "informal";

const ITEMS: SegmentedTabItem<PurchasesViewKey>[] = [
  { value: "list", label: "Listar", icon: <FileText />, tone: "brand" },
  { value: "add", label: "Añadir con comprobante", icon: <Plus />, tone: "brand" },
  { value: "informal", label: "Añadir sin comprobante", icon: <Receipt />, tone: "brand" },
];

/** View switcher of the purchases module: keeps the active view in the `?tab=` query parameter. */
export function PurchasesViewTabs({ active }: Readonly<{ active: PurchasesViewKey }>) {
  const router = useRouter();

  return (
    <SegmentedTabs
      items={ITEMS}
      value={active}
      onValueChange={(view) => router.push(`/purchases/list?tab=${view}`)}
      ariaLabel="Vistas de compras"
      className="max-w-full overflow-x-auto"
    />
  );
}
