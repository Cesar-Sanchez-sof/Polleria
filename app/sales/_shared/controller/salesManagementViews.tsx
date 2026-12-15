"use client";

import {
  AlertCircle,
  BellRing,
  Building,
  CircleDollarSign,
  FileText,
  GlassWater,
  Image as ImageIcon,
  LayoutGrid,
  Printer,
  Receipt,
  User,
  Users,
} from "lucide-react";

import { useMemo } from "react";

import { normalizeFilterText } from "@/components/shared/AdvancedFilterBar";

import { type DataTableColumn } from "@/components/shared/DataTable";

import { RowActions } from "@/components/shared/RowActions";

import { type SegmentedTabItem } from "@/components/shared/SegmentedTabs";

import { Tag } from "@/components/shared/TagCell";

import {
  type CustomerItem,
  formatCurrency,
  type IssuedVoucher,
} from "@/lib/services/sales/tables.service";
import type { SalesManagementActions } from "./salesManagementActions";
import type { TabType } from "./salesManagementUtils";
import type { SalesManagementSelectors } from "./useSalesManagementSelectors";
import type { SalesManagementState } from "./useSalesManagementState";

export function useSalesManagementViews(
  state: SalesManagementState,
  selectors: SalesManagementSelectors,
  actions: SalesManagementActions,
) {
  const {
    isSalonTab,
    summary,
    orderToCharge,
    paymentSource,
    customers,
    saleVouchers,
    voucherSearch,
    voucherTypeFilter,
    voucherPaymentFilter,
    voucherOriginFilter,
    voucherCustomerFilter,
    setIssuedVoucher,
    setTicketModalOpen,
    setYapeProofModalOpen,
  } = state;
  const { onlyReadyCount, uncollectedPayments } = selectors;
  const { selectCustomerForSale } = actions;
  const customerColumns: DataTableColumn<CustomerItem>[] = [
    {
      key: "document",
      header: "Documento",
      sortable: true,
      sortValue: (cli) => cli.documentNumber,
      cell: (cli) => (
        <div className="flex items-center gap-2">
          <Tag tone={cli.documentNumber.length === 11 ? "amber" : "blue"} size="sm">
            {cli.documentNumber.length === 11 ? "RUC" : "DNI"}
          </Tag>
          <span className="font-mono font-bold text-slate-900">{cli.documentNumber}</span>
        </div>
      ),
    },
    {
      key: "personType",
      header: "Tipo",
      cell: (cli) => (
        <Tag tone={cli.personType === "Legal" ? "blue" : "neutral"} variant="soft" size="sm">
          {cli.personType === "Legal" ? "Jurídica" : "Natural"}
        </Tag>
      ),
    },
    {
      key: "name",
      header: "Cliente / Razón Social",
      sortable: true,
      sortValue: (cli) => cli.fullName,
      primary: {
        title: (cli) => cli.fullName,
        icon: (cli) => (cli.personType === "Legal" ? <Building /> : <User />),
        iconTone: "neutral",
      },
    },
    {
      key: "phone",
      header: "Teléfono",
      cellClassName: "font-mono text-slate-600",
      cell: (cli) => cli.phone || "—",
    },
    {
      key: "purchases",
      header: "Compras",
      align: "center",
      sortable: true,
      sortValue: (cli) => cli.totalPurchases,
      cell: (cli) => (
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">
          {cli.totalPurchases}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Acción",
      align: "right",
      cell: (cli) => (
        <RowActions
          mode="label"
          variant="outline"
          size="sm"
          actions={[
            {
              key: "invoice",
              label: "Facturar",
              onClick: () => selectCustomerForSale(cli),
            },
          ]}
        />
      ),
    },
  ];
  // Pestañas del módulo: Salón (mesas, bebidas, listos, no cobrados) o Caja (ventanilla, clientes, facturas).
  const salesTabItems: SegmentedTabItem<TabType>[] = isSalonTab
    ? [
        {
          value: "tables",
          label: (
            <>
              <span className="sm:hidden">Mesas</span>
              <span className="hidden sm:inline">Salón de Mesas</span>
            </>
          ),
          count: `${summary.occupied}/${summary.total}`,
          tone: "brand",
          icon: <LayoutGrid />,
        },
        {
          value: "drinks",
          label: (
            <>
              <span className="sm:hidden">Bebidas</span>
              <span className="hidden sm:inline">Despacho de Bebidas</span>
            </>
          ),
          tone: "info",
          icon: <GlassWater className="text-blue-600" />,
        },
        {
          value: "kitchen",
          label: (
            <>
              <span className="sm:hidden">Listos</span>
              <span className="hidden sm:inline">Pedidos Listos</span>
            </>
          ),
          count: onlyReadyCount,
          tone: "brand",
          icon: <BellRing className={onlyReadyCount > 0 ? "animate-bounce text-red-600" : ""} />,
        },
        {
          value: "payments",
          label: (
            <>
              <span className="sm:hidden">No cobrados</span>
              <span className="hidden sm:inline">Pedidos no cobrados</span>
            </>
          ),
          count: uncollectedPayments.length,
          tone: "warning",
          icon: <AlertCircle className="text-amber-600" />,
        },
      ]
    : [
        {
          value: "cashier",
          label: orderToCharge ? `Ventanilla (${paymentSource})` : "Ventanilla",
          tone: "brand",
          icon: <CircleDollarSign />,
        },
        {
          value: "customers",
          label: "Clientes",
          count: customers.length,
          tone: "brand",
          icon: <Users />,
        },
        {
          value: "invoices",
          label: (
            <>
              <span className="sm:hidden">Ventas</span>
              <span className="hidden sm:inline">Boletas y facturas</span>
            </>
          ),
          count: saleVouchers.length,
          tone: "brand",
          icon: <Receipt />,
        },
      ];
  const filteredSaleVouchers = useMemo(() => {
    const q = normalizeFilterText(voucherSearch.trim());
    return saleVouchers.filter((voucher) => {
      const matchesSearch =
        !q ||
        [
          voucher.fullCode,
          voucher.customer.firstName,
          voucher.customer.documentNumber,
          voucher.origin,
          voucher.paymentMethod,
          ...voucher.items.map((item) => item.name),
        ].some((value) => normalizeFilterText(value).includes(q));
      const matchesType =
        voucherTypeFilter === "todos" || voucher.voucherType === voucherTypeFilter;
      const matchesPayment =
        voucherPaymentFilter === "todos" ||
        normalizeFilterText(voucher.paymentMethod).includes(
          normalizeFilterText(voucherPaymentFilter),
        );
      const matchesOrigin =
        voucherOriginFilter === "todos" ||
        normalizeFilterText(voucher.origin).includes(normalizeFilterText(voucherOriginFilter));
      const voucherCustomerKey = String(
        (
          voucher.customer as typeof voucher.customer & {
            id?: number | string;
          }
        ).id ??
          voucher.customer.documentNumber ??
          voucher.customer.firstName,
      );
      const matchesCustomer =
        voucherCustomerFilter === "todos" || voucherCustomerKey === voucherCustomerFilter;
      return matchesSearch && matchesType && matchesPayment && matchesOrigin && matchesCustomer;
    });
  }, [
    saleVouchers,
    voucherSearch,
    voucherTypeFilter,
    voucherPaymentFilter,
    voucherOriginFilter,
    voucherCustomerFilter,
  ]);
  const voucherCustomerOptions = useMemo(() => {
    const map = new Map<string, string>();
    for (const voucher of saleVouchers) {
      const key = String(
        (
          voucher.customer as typeof voucher.customer & {
            id?: number | string;
          }
        ).id ??
          voucher.customer.documentNumber ??
          voucher.customer.firstName,
      );
      if (!map.has(key)) {
        const doc = voucher.customer.documentNumber ? ` (${voucher.customer.documentNumber})` : "";
        map.set(key, `${voucher.customer.firstName}${doc}`);
      }
    }
    return Array.from(map.entries())
      .map(([value, label]) => ({ value, label }))
      .sort((a, b) => a.label.localeCompare(b.label, "es"));
  }, [saleVouchers]);
  const voucherPaymentOptions = useMemo(
    () =>
      Array.from(
        new Set(saleVouchers.map((voucher) => voucher.paymentMethod).filter(Boolean)),
      ).sort((a, b) => a.localeCompare(b, "es")),
    [saleVouchers],
  );
  const voucherOriginOptions = useMemo(
    () =>
      Array.from(new Set(saleVouchers.map((voucher) => voucher.origin).filter(Boolean))).sort(
        (a, b) => a.localeCompare(b, "es"),
      ),
    [saleVouchers],
  );
  const voucherColumns: DataTableColumn<IssuedVoucher>[] = [
    {
      key: "code",
      header: "Comprobante",
      width: "min-w-[170px]",
      sortable: true,
      sortValue: (comp) => comp.fullCode,
      cell: (comp) => (
        <div className="flex items-center gap-2">
          <Tag tone={comp.voucherType === "Factura" ? "blue" : "neutral"} size="sm">
            {comp.voucherType}
          </Tag>
          <span className="font-mono text-xs font-bold text-foreground">{comp.fullCode}</span>
        </div>
      ),
    },
    {
      key: "issuedAt",
      header: "Fecha y Hora",
      width: "w-40",
      sortable: true,
      sortValue: (comp) => new Date(comp.issuedAt).getTime(),
      cellClassName: "font-mono text-[11px] text-muted-foreground",
      cell: (comp) =>
        new Date(comp.issuedAt).toLocaleString("es-PE", {
          dateStyle: "short",
          timeStyle: "short",
        }),
    },
    {
      key: "customer",
      header: "Cliente",
      width: "min-w-[200px]",
      sortable: true,
      sortValue: (comp) => comp.customer.firstName,
      primary: {
        title: (comp) => comp.customer.firstName,
        subtitle: (comp) => `Doc: ${comp.customer.documentNumber}`,
        subtitleMono: true,
        icon: <Users />,
        iconTone: "neutral",
      },
    },
    {
      key: "origin",
      header: "Origen",
      width: "w-32",
      sortable: true,
      sortValue: (comp) => comp.origin,
      cellClassName: "text-xs font-semibold text-muted-foreground",
      cell: (comp) => comp.origin,
    },
    {
      key: "paymentMethod",
      header: "Método Pago",
      width: "w-36",
      cell: (comp) => (
        <Tag tone="neutral" size="sm">
          {comp.paymentMethod}
        </Tag>
      ),
    },
    {
      key: "total",
      header: "Total",
      align: "right",
      width: "w-32",
      sortable: true,
      sortValue: (comp) => Number(comp.total),
      cellClassName: "font-mono text-sm font-extrabold text-red-700",
      cell: (comp) => formatCurrency(comp.total),
    },
    {
      key: "actions",
      header: "Acción",
      align: "right",
      width: "w-40",
      cell: (comp) => (
        <RowActions
          mode="both"
          size="sm"
          actions={[
            {
              key: "ticket",
              label: "Ver Ticket",
              icon: <Printer />,
              tone: "neutral",
              onClick: () => {
                setIssuedVoucher(comp);
                setTicketModalOpen(true);
              },
            },
            {
              key: "yape-proof",
              label: "Ver Yape",
              icon: <ImageIcon />,
              tone: "amber",
              hidden: !comp.yapeProofUrl,
              onClick: () => {
                setIssuedVoucher(comp);
                setYapeProofModalOpen(true);
              },
            },
            {
              key: "pdf",
              label: "PDF",
              icon: <FileText />,
              tone: "blue",
              hidden: !comp.voucherUrl,
              href: comp.voucherUrl,
            },
          ]}
        />
      ),
    },
  ];
  return {
    customerColumns,
    salesTabItems,
    filteredSaleVouchers,
    voucherCustomerOptions,
    voucherPaymentOptions,
    voucherOriginOptions,
    voucherColumns,
  };
}

export type SalesManagementViews = ReturnType<typeof useSalesManagementViews>;
