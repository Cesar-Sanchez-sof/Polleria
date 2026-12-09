"use client";

import { AdvancedFilterBar } from "@/components/shared/AdvancedFilterBar";

import { DataTable } from "@/components/shared/DataTable";

import { StatCard } from "@/components/shared/StatCard";

import {
  NativeSelect,
  NativeSelectOption,
} from "@/components/ui/native-select";

import {
  CreditCard,
  Receipt,
  Banknote,
  QrCode,
  TrendingUp,
} from "lucide-react";

import { formatCurrency } from "@/lib/services/sales/tables.service";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesInvoicesTab({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    activeTab,
    filtersOpen,
    saleVouchers,
    dailySummary,
    salesDateFilter,
    setSalesDateFilter,
    voucherSearch,
    setVoucherSearch,
    voucherTypeFilter,
    setVoucherTypeFilter,
    voucherPaymentFilter,
    setVoucherPaymentFilter,
    voucherOriginFilter,
    setVoucherOriginFilter,
    voucherCustomerFilter,
    setVoucherCustomerFilter,
    filteredSaleVouchers,
    voucherCustomerOptions,
    voucherPaymentOptions,
    voucherOriginOptions,
    voucherColumns,
  } = controller;
  if (activeTab !== "invoices") return null;
  return (
        <main className="flex-1 w-full min-w-0 p-3 sm:p-6 flex flex-col gap-5">
          {/* Tarjetas KPI de Resumen de Ventas Diarias */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-4 lg:grid-cols-4">
            <StatCard
              enableGradient={false}
              enableHover={false}
              tone="brand"
              icon={<TrendingUp />}
              label="Total Recaudado"
              value={formatCurrency(dailySummary.totalCollected)}
              colorValue
              footerLeft={`${dailySummary.salesCount} comprobantes emitidos`}
            />
            <StatCard
              enableGradient={false}
              enableHover={false}
              tone="emerald"
              icon={<Banknote />}
              label="Efectivo en Caja"
              value={formatCurrency(dailySummary.methodsBreakdown.cash)}
              colorValue
              footerLeft="Dinero físico disponible"
            />
            <StatCard
              enableGradient={false}
              enableHover={false}
              tone="purple"
              icon={<QrCode />}
              label="Yape QR"
              value={formatCurrency(dailySummary.methodsBreakdown.yape)}
              colorValue
              footerLeft="Pagos digitales QR"
            />
            <StatCard
              enableGradient={false}
              enableHover={false}
              tone="blue"
              icon={<CreditCard />}
              label="POS / Tarjetas"
              value={formatCurrency(dailySummary.methodsBreakdown.card)}
              colorValue
              footerLeft="Tarjetas & Terminal POS"
            />
          </div>

          {filtersOpen && (
            <AdvancedFilterBar
              search={voucherSearch}
              onSearchChange={setVoucherSearch}
              searchPlaceholder="Buscar comprobante, cliente, documento, origen o producto..."
              activeFilterCount={
                Number(salesDateFilter !== "hoy") +
                Number(voucherTypeFilter !== "todos") +
                Number(voucherPaymentFilter !== "todos") +
                Number(voucherOriginFilter !== "todos") +
                Number(voucherCustomerFilter !== "todos")
              }
              hasActiveFilters={
                Boolean(voucherSearch.trim()) ||
                salesDateFilter !== "hoy" ||
                voucherTypeFilter !== "todos" ||
                voucherPaymentFilter !== "todos" ||
                voucherOriginFilter !== "todos" ||
                voucherCustomerFilter !== "todos"
              }
              onClear={() => {
                setVoucherSearch("");
                setSalesDateFilter("hoy");
                setVoucherTypeFilter("todos");
                setVoucherPaymentFilter("todos");
                setVoucherOriginFilter("todos");
                setVoucherCustomerFilter("todos");
              }}
              resultCount={filteredSaleVouchers.length}
              itemLabel={`de ${saleVouchers.length} comprobantes`}
            >
              <label htmlFor="inv-date-filter" className="flex min-w-[145px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Fecha
                <NativeSelect
                  id="inv-date-filter"
                  value={salesDateFilter}
                  onChange={(e) => setSalesDateFilter(e.target.value)}
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="hoy">Hoy</NativeSelectOption>
                  <NativeSelectOption value="todas">
                    Todas las fechas
                  </NativeSelectOption>
                </NativeSelect>
              </label>
              <label htmlFor="inv-type-filter" className="flex min-w-[145px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Comprobante
                <NativeSelect
                  id="inv-type-filter"
                  value={voucherTypeFilter}
                  onChange={(e) =>
                    setVoucherTypeFilter(
                      e.target.value as typeof voucherTypeFilter,
                    )
                  }
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">Todos</NativeSelectOption>
                  <NativeSelectOption value="Boleta">Boleta</NativeSelectOption>
                  <NativeSelectOption value="Factura">
                    Factura
                  </NativeSelectOption>
                  <NativeSelectOption value="Ticket">Ticket</NativeSelectOption>
                </NativeSelect>
              </label>
              <label htmlFor="inv-payment-filter" className="flex min-w-[150px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Pago
                <NativeSelect
                  id="inv-payment-filter"
                  value={voucherPaymentFilter}
                  onChange={(e) => setVoucherPaymentFilter(e.target.value)}
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">
                    Todos los medios
                  </NativeSelectOption>
                  {voucherPaymentOptions.map((method) => (
                    <NativeSelectOption key={method} value={method}>
                      {method}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
              </label>
              <label htmlFor="inv-origin-filter" className="flex min-w-[150px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Origen
                <NativeSelect
                  id="inv-origin-filter"
                  value={voucherOriginFilter}
                  onChange={(e) => setVoucherOriginFilter(e.target.value)}
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">
                    Todos los orígenes
                  </NativeSelectOption>
                  {voucherOriginOptions.map((origin) => (
                    <NativeSelectOption key={origin} value={origin}>
                      {origin}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
              </label>
              <label htmlFor="inv-customer-filter" className="flex min-w-[170px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Cliente
                <NativeSelect
                  id="inv-customer-filter"
                  value={voucherCustomerFilter}
                  onChange={(e) => setVoucherCustomerFilter(e.target.value)}
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">
                    Todos los clientes
                  </NativeSelectOption>
                  {voucherCustomerOptions.map((c) => (
                    <NativeSelectOption key={c.value} value={c.value}>
                      {c.label}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
              </label>
            </AdvancedFilterBar>
          )}

          {/* Tabla de Facturas y Boletas */}
          <DataTable
            columns={voucherColumns}
            rows={filteredSaleVouchers}
            rowKey={(comp) => comp.id}
            defaultSort={{ key: "issuedAt", direction: "desc" }}
            pageResetKey={`${salesDateFilter}|${voucherSearch}|${voucherTypeFilter}|${voucherPaymentFilter}|${voucherOriginFilter}|${voucherCustomerFilter}`}
            pagination={{ defaultPageSize: 15, itemLabel: "comprobantes" }}
            emptyState={{
              icon: <Receipt className="h-7 w-7" />,
              title:
                "No se han emitido comprobantes para la fecha seleccionada.",
            }}
          />
        </main>
  );
}
