"use client";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";
import { SalesTablesTab } from "@/components/sales/SalesTablesTab";
import { SalesDrinksTab } from "@/components/sales/SalesDrinksTab";
import { SalesKitchenTab } from "@/components/sales/SalesKitchenTab";
import { SalesPaymentsTab } from "@/components/sales/SalesPaymentsTab";
import { SalesCashierTab } from "@/components/sales/SalesCashierTab";
import { SalesCustomersTab } from "@/components/sales/SalesCustomersTab";
import { SalesInvoicesTab } from "@/components/sales/SalesInvoicesTab";

export function SalesTabs({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  return (
    <>
      <SalesTablesTab controller={controller} />
      <SalesDrinksTab controller={controller} />
      <SalesKitchenTab controller={controller} />
      <SalesPaymentsTab controller={controller} />
      <SalesCashierTab controller={controller} />
      <SalesCustomersTab controller={controller} />
      <SalesInvoicesTab controller={controller} />
    </>
  );
}
