"use client";

import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { NewCustomerDialog } from "../../cash/customers/NewCustomerDialog";
import { NotesAndDrinkDialogs } from "./dialogs/NotesAndDrinkDialogs";
import { OrderTakeDialog } from "./dialogs/OrderTakeDialog";
import { TicketAndCancelDialogs } from "./dialogs/TicketAndCancelDialogs";
import { ViewOrderDialog } from "./dialogs/ViewOrderDialog";
import { WaiterPaymentDialog } from "./dialogs/WaiterPaymentDialog";

export function SalesOrderDialogs({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  return (
    <>
      <OrderTakeDialog controller={controller} />
      <ViewOrderDialog controller={controller} />
      <WaiterPaymentDialog controller={controller} />
      <NewCustomerDialog controller={controller} />
      <NotesAndDrinkDialogs controller={controller} />
      <TicketAndCancelDialogs controller={controller} />
    </>
  );
}
