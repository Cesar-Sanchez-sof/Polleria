import { PurchaseOrderStatus } from "@prisma/client";
import {
  ArrowRight,
  Boxes,
  FileText,
  PackageCheck,
  Receipt,
  Repeat,
  ShoppingCart,
  Users,
} from "lucide-react";
import Link from "next/link";
import React from "react";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { requireServerPermission } from "@/lib/auth/guard";
import { getPurchaseVouchers } from "@/lib/services/purchases/invoices";
import { getProducts } from "@/lib/services/purchases/product";
import { getPurchaseOrders } from "@/lib/services/purchases/purchase-order";
import { getSuppliers } from "@/lib/services/purchases/supplier";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Purchases & Inventory Module | Pollería",
};

export default async function PurchasesDashboardPage() {
  await requireServerPermission("compras.ver");
  const [suppliers, products, orders, vouchers] = await Promise.all([
    getSuppliers().catch(() => []),
    getProducts().catch(() => []),
    getPurchaseOrders().catch(() => []),
    getPurchaseVouchers().catch(() => []),
  ]);

  const totalSuppliers = suppliers.filter((p) => p.active).length;
  const lowStockProducts = products.filter(
    (i) => Number(i.currentStock) <= Number(i.minimumStock),
  ).length;
  const pendingOrders = orders.filter(
    (o) =>
      o.status === PurchaseOrderStatus.Pending ||
      o.status === PurchaseOrderStatus.PartiallyReceived,
  ).length;
  const pendingPaymentVouchers = vouchers.filter((c) => c.paymentStatus !== "Pagado").length;

  const modules = [
    {
      title: "1. Gestión de Proveedores",
      description: "Catálogo completo de proveedores, RUC, contactos y estado de actividad.",
      href: "/purchases/suppliers",
      icon: Users,
      badge: `${totalSuppliers} activos`,
      color: "text-blue-600 bg-blue-50 border-blue-200",
    },
    {
      title: "2. Órdenes de Compra",
      description: "Generar pedidos a proveedores con líneas de insumos y fechas esperadas.",
      href: "/purchases/list?tab=add",
      icon: ShoppingCart,
      badge: `${pendingOrders} pendientes`,
      color: "text-indigo-600 bg-indigo-50 border-indigo-200",
    },
    {
      title: "3. Recepción de Compra",
      description: "Registrar el ingreso físico de insumos a almacén y actualizar el Kardex.",
      href: "/purchases/receiving",
      icon: PackageCheck,
      badge: `${pendingOrders} por recepcionar`,
      color: "text-emerald-600 bg-emerald-50 border-emerald-200",
    },
    {
      title: "4. Facturas de Proveedor",
      description: "Registrar comprobantes de pago (facturas/boletas) y pagos realizados.",
      href: "/purchases/supplier-invoices",
      icon: FileText,
      badge: `${pendingPaymentVouchers} por pagar`,
      color: "text-purple-600 bg-purple-50 border-purple-200",
    },
    {
      title: "5. Inventario e Insumos",
      description: "Control de stocks actuales, stocks mínimos y registro de ajustes físicos.",
      href: "/purchases/inventory",
      icon: Boxes,
      badge: lowStockProducts > 0 ? `${lowStockProducts} bajo stock` : `${products.length} insumos`,
      color:
        lowStockProducts > 0
          ? "text-rose-600 bg-rose-50 border-rose-200"
          : "text-emerald-600 bg-emerald-50 border-emerald-200",
    },
    {
      title: "6. Transformación de Insumos",
      description: "Mini-producción para convertir materias primas en productos terminados.",
      href: "/purchases/transformation",
      icon: Repeat,
      badge: "Producción",
      color: "text-amber-600 bg-amber-50 border-amber-200",
    },
    {
      title: "7. Compra Menor Sin Comprobante",
      description: "Ingreso directo de compras informales de bajo monto al inventario.",
      href: "/purchases/list?tab=informal",
      icon: Receipt,
      badge: "Registro directo",
      color: "text-teal-600 bg-teal-50 border-teal-200",
    },
  ];

  return (
    <>
      <ModuleHeader
        title="Compras, Inventario y Proveedores"
        subtitle="Gestión integral de abastecimiento, recepción, facturación y control de inventarios"
        icon={ShoppingCart}
        iconClassName="bg-red-100 text-red-700"
      />
      <main className="relative flex-1 w-full min-w-0 p-3 sm:p-4 md:p-6">
        <div className="flex flex-col w-full gap-5">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {modules.map((module) => {
              const Icon = module.icon;
              return (
                <Card key={module.href} className="hover:shadow-md transition-all border group">
                  <CardHeader className="space-y-2 pb-3">
                    <div className="flex items-center justify-between">
                      <div className={`p-2.5 rounded-lg border ${module.color}`}>
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="text-xs font-semibold px-2 py-0.5 rounded-full border bg-muted/40">
                        {module.badge}
                      </span>
                    </div>
                    <CardTitle className="text-base group-hover:text-primary transition-colors">
                      {module.title}
                    </CardTitle>
                    <CardDescription className="text-xs line-clamp-2">
                      {module.description}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="pt-0">
                    <Link href={module.href} className="block w-full">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="w-full justify-between text-xs font-medium"
                      >
                        Acceder al módulo <ArrowRight className="h-3.5 w-3.5 ml-1" />
                      </Button>
                    </Link>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </main>
    </>
  );
}
