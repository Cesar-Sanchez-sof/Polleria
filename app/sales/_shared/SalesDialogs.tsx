"use client";

import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { SalesCashDialogs } from "@/app/sales/cash/counter/SalesCashDialogs";
import { SalesOrderDialogs } from "@/app/sales/dining-room/orders/SalesOrderDialogs";

export function SalesDialogs({ controller }: Readonly<{ controller: SalesManagementController }>) {
  return (
    <>
      <SalesOrderDialogs controller={controller} />
      <SalesCashDialogs controller={controller} />
    </>
  );
}
