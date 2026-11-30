"use client";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";
import { SalesOrderDialogs } from "@/components/sales/SalesOrderDialogs";
import { SalesCashDialogs } from "@/components/sales/SalesCashDialogs";

export function SalesDialogs({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  return (
    <>
      <SalesOrderDialogs controller={controller} />
      <SalesCashDialogs controller={controller} />
    </>
  );
}
