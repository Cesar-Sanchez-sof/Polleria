"use client";

import { SalesCashDialogs } from "@/components/sales/SalesCashDialogs";
import { SalesOrderDialogs } from "@/components/sales/SalesOrderDialogs";
import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesDialogs({ controller }: Readonly<{ controller: SalesManagementController }>) {
  return (
    <>
      <SalesOrderDialogs controller={controller} />
      <SalesCashDialogs controller={controller} />
    </>
  );
}
