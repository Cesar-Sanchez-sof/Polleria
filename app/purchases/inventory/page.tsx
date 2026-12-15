import React from "react";
import { InventoryTable } from "@/components/purchases/inventory/InventoryTable";
import { getProducts } from "@/lib/services/purchases/product";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Inventario | Compras",
};

export default async function InventoryPage() {
  const products = await getProducts();

  return <InventoryTable initialProducts={JSON.parse(JSON.stringify(products))} />;
}
