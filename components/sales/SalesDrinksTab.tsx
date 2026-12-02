"use client";

import { DrinksDispatchBoard } from "@/components/restaurant/DrinksDispatchBoard";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesDrinksTab({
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
