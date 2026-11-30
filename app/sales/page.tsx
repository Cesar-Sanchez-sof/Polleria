"use client";

import { Suspense } from "react";
import { SegmentedTabs } from "@/components/shared/SegmentedTabs";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { Button } from "@/components/ui/button";

import { Utensils, ShoppingBag, Receipt } from "lucide-react";

import { useSalesManagement } from "@/components/sales/useSalesManagement";
import { SalesTabs } from "@/components/sales/SalesTabs";
import { SalesDialogs } from "@/components/sales/SalesDialogs";

function SalesManagementContent() {
  const salesController = useSalesManagement();
  const {
    activeTab,
    filtersOpen,
    setFiltersOpen,
    currentTime,
    isRealtimeConnected,
    loading,
    loadData,
    setNewCustomerType,
    setNewCustomerDoc,
    setNewCustomerName,
    setNewCustomerLastName,
    setNewCustomerPhone,
    setNewCustomerModalOpen,
    goToTab,
    openTakeawayOrder,
    salesTabItems,
  } = salesController;
  return (
    <>
      <ModuleHeader
        title="Ventas & Salón"
        subtitle="Mesas, clientes, ventas diarias, cobro de mozo y ventanilla"
        icon={Utensils}
        iconClassName="bg-red-100 text-red-700"
        enableFilter={(
          ["cashier", "customers", "invoices"] as string[]
        ).includes(activeTab)}
        filterOpen={filtersOpen}
        onFilterToggle={() => setFiltersOpen((open) => !open)}
        enableRefresh
        refreshing={loading}
        onRefresh={() => loadData()}
        enableAddNew={activeTab === "customers"}
        addNewLabel="Nuevo cliente"
        onAddNew={() => {
          setNewCustomerType("Natural");
          setNewCustomerDoc("");
          setNewCustomerName("");
          setNewCustomerLastName("");
          setNewCustomerPhone("");
          setNewCustomerModalOpen(true);
        }}
        primaryButton={
          activeTab === "invoices" ? (
            <Button
              onClick={() => goToTab("cashier")}
              className="bg-red-700 hover:bg-red-800 text-white font-bold text-xs h-8 sm:h-9 px-2.5 sm:px-4 rounded-xl flex items-center gap-1.5 shadow-xs cursor-pointer"
            >
              <Receipt className="w-4 h-4" />
              <span>Nueva Venta</span>
            </Button>
          ) : activeTab !== "customers" ? (
            <Button
              onClick={openTakeawayOrder}
              className="bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs h-8 sm:h-9 px-2.5 sm:px-4 rounded-xl flex items-center gap-1.5 shadow-xs cursor-pointer"
            >
              <ShoppingBag className="w-4 h-4" />
              <span className="hidden sm:inline">+ Para Llevar</span>
              <span className="sm:hidden">+ Llevar</span>
            </Button>
          ) : undefined
        }
      >
        <div className="flex items-center gap-2 sm:gap-3 shrink-0">
          <div className="hidden lg:flex items-center gap-2 bg-slate-100 px-3 py-1.5 rounded-full border border-slate-200 text-xs font-mono font-semibold text-slate-700">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></span>
            <span>{currentTime || "12:00:00"}</span>
          </div>

          <div
            className={`hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold border transition-all ${
              isRealtimeConnected
                ? "bg-emerald-50 text-emerald-800 border-emerald-300"
                : "bg-amber-50 text-amber-800 border-amber-300"
            }`}
            title={
              isRealtimeConnected
                ? "Conexión en tiempo real activa (WebSockets / SSE)"
                : "Reconectando con el servidor en tiempo real..."
            }
          >
            <span
              className={`w-2 h-2 rounded-full ${
                isRealtimeConnected
                  ? "bg-emerald-500 animate-pulse"
                  : "bg-amber-500"
              }`}
            />
            <span>{isRealtimeConnected ? "En Vivo" : "Sincronizando..."}</span>
          </div>
        </div>
      </ModuleHeader>
      <div className="no-scrollbar overflow-x-auto border-b border-slate-200 bg-white px-3 py-3 sm:px-6">
        <SegmentedTabs
          items={salesTabItems}
          value={activeTab}
          onValueChange={goToTab}
          variant="segmented"
          size="md"
          rounded="xl"
          hideZeroCount
          ariaLabel="Secciones de ventas"
          className="min-w-max"
        />
      </div>
      <SalesTabs controller={salesController} />
      <SalesDialogs controller={salesController} />
    </>
  );
}

export default function SalesPage() {
  return (
    <Suspense
      fallback={
        <div className="p-8 text-center text-xs text-slate-500">
          Cargando Módulo de Ventas...
        </div>
      }
    >
      <SalesManagementContent />
    </Suspense>
  );
}
