"use client";

import { Card } from "@/components/ui/card";

import { AdvancedFilterBar } from "@/components/shared/AdvancedFilterBar";

import { DataTable } from "@/components/shared/DataTable";

import {
  NativeSelect,
  NativeSelectOption,
} from "@/components/ui/native-select";

import { Users } from "lucide-react";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesCustomersTab({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    activeTab,
    filtersOpen,
    customers,
    customerSearch,
    setCustomerSearch,
    customerDocumentFilter,
    setCustomerDocumentFilter,
    customerTypeFilter,
    setCustomerTypeFilter,
    customerContactFilter,
    setCustomerContactFilter,
    filteredCustomers,
    customerColumns,
  } = controller;
  if (activeTab !== "customers") return null;
  return (
    <main className="flex-1 w-full min-w-0 p-3 sm:p-6 flex flex-col gap-5">
          {filtersOpen && (
            <AdvancedFilterBar
              search={customerSearch}
              onSearchChange={setCustomerSearch}
              searchPlaceholder="Buscar DNI, RUC, nombre o teléfono..."
              activeFilterCount={
                Number(customerDocumentFilter !== "todos") +
                Number(customerTypeFilter !== "todos") +
                Number(customerContactFilter !== "todos")
              }
              hasActiveFilters={
                Boolean(customerSearch.trim()) ||
                customerDocumentFilter !== "todos" ||
                customerTypeFilter !== "todos" ||
                customerContactFilter !== "todos"
              }
              onClear={() => {
                setCustomerSearch("");
                setCustomerDocumentFilter("todos");
                setCustomerTypeFilter("todos");
                setCustomerContactFilter("todos");
              }}
              resultCount={filteredCustomers.length}
              itemLabel={`de ${customers.length} clientes`}
            >
              <label
                htmlFor="customer-doc-filter"
                className="flex min-w-[145px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground"
              >
                Documento
                <NativeSelect
                  id="customer-doc-filter"
                  value={customerDocumentFilter}
                  onChange={(e) =>
                    setCustomerDocumentFilter(
                      e.target.value as typeof customerDocumentFilter,
                    )
                  }
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">Todos</NativeSelectOption>
                  <NativeSelectOption value="dni">DNI</NativeSelectOption>
                  <NativeSelectOption value="ruc">RUC</NativeSelectOption>
                </NativeSelect>
              </label>
              <label
                htmlFor="customer-type-filter"
                className="flex min-w-[145px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground"
              >
                Tipo
                <NativeSelect
                  id="customer-type-filter"
                  value={customerTypeFilter}
                  onChange={(e) =>
                    setCustomerTypeFilter(
                      e.target.value as typeof customerTypeFilter,
                    )
                  }
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">Todos</NativeSelectOption>
                  <NativeSelectOption value="Natural">
                    Persona natural
                  </NativeSelectOption>
                  <NativeSelectOption value="Legal">
                    Persona jurídica
                  </NativeSelectOption>
                </NativeSelect>
              </label>
              <label
                htmlFor="customer-contact-filter"
                className="flex min-w-[145px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground"
              >
                Contacto
                <NativeSelect
                  id="customer-contact-filter"
                  value={customerContactFilter}
                  onChange={(e) =>
                    setCustomerContactFilter(
                      e.target.value as typeof customerContactFilter,
                    )
                  }
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">
                    Cualquier contacto
                  </NativeSelectOption>
                  <NativeSelectOption value="con-telefono">
                    Con teléfono
                  </NativeSelectOption>
                  <NativeSelectOption value="sin-telefono">
                    Sin teléfono
                  </NativeSelectOption>
                </NativeSelect>
              </label>
            </AdvancedFilterBar>
          )}

          <Card className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-xs">
            <DataTable
              columns={customerColumns}
              rows={filteredCustomers}
              rowKey={(cli) => cli.id}
              density="compact"
              enableCard={false}
              pageResetKey={`${customerSearch}|${customerDocumentFilter}|${customerTypeFilter}|${customerContactFilter}`}
              pagination={{ defaultPageSize: 15, itemLabel: "clientes" }}
              emptyState={{
                icon: <Users className="h-7 w-7" />,
                title: "No se encontraron clientes registrados.",
                description: customerSearch
                  ? "Prueba con otro DNI, RUC o nombre."
                  : "Registra el primer cliente con «Nuevo Cliente».",
              }}
            />
          </Card>
        </main>
  );
}
