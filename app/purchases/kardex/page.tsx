import { KardexPage } from "@/components/purchases/inventory/KardexPage";
import { getProducts } from "@/lib/services/purchases/product";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Kardex | Compras",
};

export default async function KardexRoutePage() {
  const products = await getProducts();

  return (
    <KardexPage
      products={products.map((product) => ({
        id: product.id,
        name: product.name,
        unitOfMeasure: product.unitOfMeasure,
      }))}
    />
  );
}
