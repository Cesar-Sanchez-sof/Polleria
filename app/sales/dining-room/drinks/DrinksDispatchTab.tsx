"use client";

import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { DrinksDispatchBoard } from "@/components/restaurant/DrinksDispatchBoard";

export function DrinksDispatchTab({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const { activeTab } = controller;
  return (
    <>
      {activeTab === "drinks" && (
        <main className="flex-1 w-full min-w-0 p-3 sm:p-6 flex flex-col gap-5">
          <DrinksDispatchBoard />
        </main>
      )}
    </>
  );
}
