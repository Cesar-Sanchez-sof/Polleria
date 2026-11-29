"use client";

import { KardexDialog } from "@/components/purchases/inventory/KardexDialog";

interface KardexProduct {
  id: number;
  name: string;
  unitOfMeasure: string;
}

export function KardexPage({
  products,
}: Readonly<{ products: KardexProduct[] }>) {
  return (
    <KardexDialog
      inline
      open
      onOpenChange={() => undefined}
      products={products}
    />
  );
}
