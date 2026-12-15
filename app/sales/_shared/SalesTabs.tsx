"use client";

import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { CounterTab } from "../cash/counter/CounterTab";
import { CustomersTab } from "../cash/customers/CustomersTab";
import { InvoicesTab } from "../cash/invoices/InvoicesTab";
import { DrinksDispatchTab } from "../dining-room/drinks/DrinksDispatchTab";
import { ReadyOrdersTab } from "../dining-room/ready-orders/ReadyOrdersTab";
import { TablesTab } from "../dining-room/tables/TablesTab";
import { UnpaidOrdersTab } from "../dining-room/unpaid-orders/UnpaidOrdersTab";

export function SalesTabs({ controller }: Readonly<{ controller: SalesManagementController }>) {
  return (
    <>
      <TablesTab controller={controller} />
      <DrinksDispatchTab controller={controller} />
      <ReadyOrdersTab controller={controller} />
      <UnpaidOrdersTab controller={controller} />
      <CounterTab controller={controller} />
      <CustomersTab controller={controller} />
      <InvoicesTab controller={controller} />
    </>
  );
}
