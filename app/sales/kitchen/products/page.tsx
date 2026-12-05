"use client";

import { AdaptiveSelect } from "@/components/ui/searchable-select";
import { AdvancedFilterBar } from "@/components/shared/AdvancedFilterBar";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  UtensilsCrossed,
  Plus,
  CheckCircle2,
  AlertCircle,
  Edit2,
  Trash2,
  ChefHat,
  Scale,
  Sparkles,
  Info,
} from "lucide-react";
import { toast } from "sonner";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { StatCard } from "@/components/shared/StatCard";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { RowActions } from "@/components/shared/RowActions";
import { determineCategory } from "@/lib/utils/product-category";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Tag } from "@/components/shared/TagCell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  NativeSelect,
  NativeSelectOption,
} from "@/components/ui/native-select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

interface RecipeItem {
  id?: number;
  ingredientId: number;
  quantityRequired: number;
  ingredientName?: string;
  unitOfMeasure?: string;
  costPerUnit?: number;
  estimatedCost?: number;
}

interface ProductItem {
  id: number;
  name: string;
  description: string;
  price: number;
  category: string;
  active: boolean;
  stock: number;
  type: "FinishedProduct" | "RawMaterial";
  unitOfMeasure: string;
  available: boolean;
  recipe: RecipeItem[];
  recipeCost: number;
}

interface IngredientOption {
  id: number;
  name: string;
  type: string;
  unitOfMeasure: string;
  currentStock: number;
  lastCost: number;
  averageCost: number;
}

interface RecipeDraftItem {
  key: string;
  ingredientId: number;
  quantityRequired: number;
}

type ProductStatusFilter = "todos" | "active" | "inactive";
type ProductStockFilter = "todos" | "agotado" | "bajo" | "disponible";
type ProductRecipeFilter = "todos" | "con-receta" | "sin-receta";
type ProductTypeFilter = "todos" | "FinishedProduct" | "RawMaterial";

function messageFromError(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback;
}

function getProductSaveLabel(saving: boolean, isEditing: boolean): string {
  if (saving) return "Guardando...";
  if (isEditing) return "Actualizar Producto";
  return "Guardar Producto";
}

interface ProductFilters {
  search: string;
  category: string;
  status: ProductStatusFilter;
  stock: ProductStockFilter;
  recipe: ProductRecipeFilter;
  type: ProductTypeFilter;
  minimumPrice: string;
  maximumPrice: string;
  minimumStock: string;
  maximumStock: string;
  minimumCost: string;
  maximumCost: string;
}

function matchesProductFilters(product: ProductItem, filters: ProductFilters): boolean {
  const search = filters.search.toLowerCase();
  const matchesSearch =
    product.name.toLowerCase().includes(search) ||
    product.description.toLowerCase().includes(search) ||
    product.recipe.some((item) => item.ingredientName?.toLowerCase().includes(search));
  const matchesCategory = filters.category === "todos" || product.category.toLowerCase() === filters.category.toLowerCase();
  const matchesStatus = filters.status === "todos" || product.active === (filters.status === "active");
  const matchesStock =
    filters.stock === "todos" ||
    (filters.stock === "agotado" && product.stock <= 0) ||
    (filters.stock === "bajo" && product.stock > 0 && product.stock <= 5) ||
    (filters.stock === "disponible" && product.available && product.stock > 0);
  const matchesRecipe =
    filters.recipe === "todos" ||
    (filters.recipe === "con-receta" && product.recipe.length > 0) ||
    (filters.recipe === "sin-receta" && product.recipe.length === 0);
  const matchesType = filters.type === "todos" || product.type === filters.type;
  const minimumPrice = filters.minimumPrice === "" ? undefined : Number(filters.minimumPrice);
  const maximumPrice = filters.maximumPrice === "" ? undefined : Number(filters.maximumPrice);
  const matchesPrice =
    (minimumPrice === undefined || product.price >= minimumPrice) &&
    (maximumPrice === undefined || product.price <= maximumPrice);
  const minimumStock = filters.minimumStock === "" ? undefined : Number(filters.minimumStock);
  const maximumStock = filters.maximumStock === "" ? undefined : Number(filters.maximumStock);
  const matchesStockRange =
    (minimumStock === undefined || product.stock >= minimumStock) &&
    (maximumStock === undefined || product.stock <= maximumStock);
  const minimumCost = filters.minimumCost === "" ? undefined : Number(filters.minimumCost);
  const maximumCost = filters.maximumCost === "" ? undefined : Number(filters.maximumCost);
  const matchesCost =
    (minimumCost === undefined || product.recipeCost >= minimumCost) &&
    (maximumCost === undefined || product.recipeCost <= maximumCost);
  return matchesSearch && matchesCategory && matchesStatus && matchesStock && matchesRecipe && matchesType && matchesPrice && matchesStockRange && matchesCost;
}

function renderProductCategory(product: ProductItem) {
  const toneByCategory = { pollos: "rose", bebidas: "blue" } as const;
  const tone = product.category in toneByCategory
    ? toneByCategory[product.category as keyof typeof toneByCategory]
    : "amber";
  return <Tag tone={tone} size="sm" className="capitalize">{product.category}</Tag>;
}

function renderProductStock(product: ProductItem) {
  return (
    <span
      className={`font-mono text-sm font-bold ${product.stock <= 0 ? "text-rose-600" : "text-foreground"}`}
      title="Se llena con compras, transformaciones o ajustes en Kardex e Inventario"
    >
      {product.stock}{" "}
      <span className="text-[10px] font-normal text-muted-foreground">{product.unitOfMeasure}</span>
    </span>
  );
}

function renderProductRecipe(product: ProductItem) {
  if (product.recipe.length === 0) {
    return <span className="flex items-center gap-1 text-[11px] italic text-muted-foreground"><Info className="h-3.5 w-3.5 text-amber-500" />Sin receta asignada</span>;
  }
  return (
    <div className="flex min-w-0 flex-wrap gap-1">
      {product.recipe.map((item) => (
        <span
          key={item.id ?? item.ingredientId}
          className="inline-flex max-w-full items-center gap-1 rounded-lg border border-border bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300"
          title={`Costo unitario: S/ ${(item.costPerUnit || 0).toFixed(2)}`}
        >
          <span className="font-bold text-primary">{item.quantityRequired} {item.unitOfMeasure}</span>
          <span className="truncate">{item.ingredientName}</span>
        </span>
      ))}
    </div>
  );
}

function renderProductCost(product: ProductItem) {
  if (product.recipeCost <= 0) return <span className="text-[11px] text-muted-foreground">—</span>;
  const margin = product.price > 0 ? Math.round(((product.price - product.recipeCost) / product.price) * 100) : 0;
  return (
    <div>
      <span className="block font-mono text-xs font-bold text-slate-700 dark:text-slate-300">S/ {product.recipeCost.toFixed(2)}</span>
      <span className={`text-[10px] font-bold ${margin > 0 ? "text-emerald-600" : "text-rose-600"}`}>Margen: {margin}%</span>
    </div>
  );
}

function renderProductStatus(product: ProductItem, onToggle: (product: ProductItem) => void) {
  return (
    <button type="button" onClick={() => onToggle(product)} className="cursor-pointer" title="Haga clic para alternar disponibilidad en la carta" aria-label={`Cambiar disponibilidad de ${product.name}`}>
      <StatusBadge tone={product.active ? "success" : "neutral"} pulse={product.active}>{product.active ? "En Carta" : "Pausado"}</StatusBadge>
    </button>
  );
}

function renderProductActions(
  product: ProductItem,
  onEdit: (product: ProductItem) => void,
  onDeactivate: (product: ProductItem) => void,
) {
  return (
    <RowActions
      size="sm"
      actions={[
        { key: "edit", label: "Editar producto y receta", icon: <Edit2 />, tone: "blue", onClick: () => onEdit(product) },
        { key: "deactivate", label: "Desactivar / ocultar producto de la carta", icon: <Trash2 />, tone: "rose", onClick: () => onDeactivate(product) },
      ]}
    />
  );
}

export default function ProductsCatalogPage() {
  const [products, setProducts] = useState<ProductItem[]>([]);
  const [ingredients, setIngredients] = useState<IngredientOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("todos");
  const [statusFilter, setStatusFilter] = useState<ProductStatusFilter>("todos");
  const [stockFilter, setStockFilter] = useState<ProductStockFilter>("todos");
  const [recipeFilter, setRecipeFilter] = useState<ProductRecipeFilter>("todos");
  const [typeFilter, setTypeFilter] = useState<ProductTypeFilter>("todos");
  const [minimumPrice, setMinimumPrice] = useState("");
  const [maximumPrice, setMaximumPrice] = useState("");
  const [minimumStock, setMinimumStock] = useState("");
  const [maximumStock, setMaximumStock] = useState("");
  const [minimumCost, setMinimumCost] = useState("");
  const [maximumCost, setMaximumCost] = useState("");
  const [filtersOpen, setFiltersOpen] = useState(false);

  // Modal Crear / Editar Producto
  const [modalOpen, setModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState<ProductItem | null>(
    null,
  );
  const [saving, setSaving] = useState(false);

  // Formulario de Producto
  const [formName, setFormName] = useState("");
  const [formPrice, setFormPrice] = useState("");
  const [formDescription, setFormDescription] = useState("");
  const [formType, setFormType] = useState<"FinishedProduct" | "RawMaterial">(
    "FinishedProduct",
  );
  const [formUnit, setFormUnit] = useState("UND");
  const [formRecipes, setFormRecipes] = useState<RecipeDraftItem[]>([]);

  // Modal Confirmar Desactivación (Eliminar producto cambiando estado)
  const [deactivateModalOpen, setDeactivateModalOpen] = useState(false);
  const [productToDeactivate, setProductToDeactivate] =
    useState<ProductItem | null>(null);

  // Cargar productos y suministros
  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [resProducts, resIngredients] = await Promise.all([
        fetch(
          "/api/products?sellable=true&includeInactive=true&includeRecipes=true",
        ),
        fetch("/api/products"),
      ]);

      if (resProducts.ok) {
        const json = await resProducts.json();
        setProducts(json.data || []);
      }
      if (resIngredients.ok) {
        const json = await resIngredients.json();
        setIngredients(json.data || []);
      }
    } catch (error: unknown) {
      toast.error(messageFromError(error, "Error al cargar la carta de productos."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  // Abrir modal para crear producto nuevo
  const handleOpenCreateModal = () => {
    setEditingProduct(null);
    setFormName("");
    setFormPrice("");
    setFormDescription("");
    setFormType("FinishedProduct");
    setFormUnit("UND");
    setFormRecipes([]);
    setModalOpen(true);
  };

  // Abrir modal para editar producto
  const handleOpenEditModal = (product: ProductItem) => {
    setEditingProduct(product);
    setFormName(product.name);
    setFormPrice(String(product.price));
    setFormDescription(product.description || "");
    setFormType(
      product.type === "RawMaterial" ? "RawMaterial" : "FinishedProduct",
    );
    setFormUnit(product.unitOfMeasure || "UND");
    setFormRecipes(
      product.recipe.map((r) => ({
        key: crypto.randomUUID(),
        ingredientId: r.ingredientId,
        quantityRequired: r.quantityRequired,
      })),
    );
    setModalOpen(true);
  };

  // Añadir fila de ingrediente a la receta
  const handleAddRecipeItem = () => {
    if (ingredients.length === 0) {
      toast.error("No hay insumos registrados en el almacén.");
      return;
    }
    // Seleccionar el primer insumo disponible que aún no esté en la receta
    const usedIds = new Set(formRecipes.map((r) => r.ingredientId));
    const firstAvailable =
      ingredients.find((s) => !usedIds.has(s.id)) || ingredients[0];

    setFormRecipes([
      ...formRecipes,
      { key: crypto.randomUUID(), ingredientId: firstAvailable.id, quantityRequired: 1 },
    ]);
  };

  // Actualizar fila de receta
  const handleUpdateRecipeItem = (
    index: number,
    field: "ingredientId" | "quantityRequired",
    val: number,
  ) => {
    const updated = [...formRecipes];
    updated[index] = { ...updated[index], [field]: val };
    setFormRecipes(updated);
  };

  // Quitar ingrediente de la receta
  const handleRemoveRecipeItem = (index: number) => {
    setFormRecipes(formRecipes.filter((_, i) => i !== index));
  };

  // Calcular costo estimado en tiempo real en el formulario
  const calculatedFormRecipeCost = useMemo(() => {
    return formRecipes.reduce((sum, item) => {
      const sup = ingredients.find((s) => s.id === item.ingredientId);
      const unitCost = sup ? sup.averageCost || sup.lastCost || 0 : 0;
      return sum + item.quantityRequired * unitCost;
    }, 0);
  }, [formRecipes, ingredients]);

  const estimatedFormMargin = useMemo(() => {
    const priceNum = Number(formPrice);
    if (!priceNum || priceNum <= 0) return 0;
    const profit = priceNum - calculatedFormRecipeCost;
    return Math.round((profit / priceNum) * 100);
  }, [formPrice, calculatedFormRecipeCost]);

  const formCategory = useMemo(
    () => determineCategory(formName, formDescription),
    [formName, formDescription],
  );

  // Guardar (Crear o Actualizar) Producto
  const handleSaveProduct = async () => {
    const name = formName.trim();
    const price = Number(formPrice);

    if (!name) {
      toast.error("Ingrese el nombre del producto.");
      return;
    }
    if (!price || price <= 0) {
      toast.error("El precio debe ser un monto mayor a cero.");
      return;
    }

    setSaving(true);
    try {
      const payload = {
        name,
        description: formDescription.trim(),
        price,
        type: formType,
        unitOfMeasure: formUnit.trim() || "UND",
        recipe: formRecipes
          .filter((r) => r.ingredientId && r.quantityRequired > 0)
          .map((r) => ({
            ingredientId: r.ingredientId,
            quantityRequired: r.quantityRequired,
          })),
      };

      const url = editingProduct
        ? `/api/products/${editingProduct.id}`
        : "/api/products";
      const method = editingProduct ? "PUT" : "POST";

      const res = await fetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const json = await res.json();
      if (!res.ok) {
        throw new Error(json.error || "Error al guardar el producto.");
      }

      toast.success(
        editingProduct
          ? "Producto actualizado correctamente."
          : "Producto creado exitosamente.",
      );
      setModalOpen(false);
      void loadData();
    } catch (error: unknown) {
      toast.error(messageFromError(error, "No se pudo guardar el producto."));
    } finally {
      setSaving(false);
    }
  };

  // Alternar estado activo / inactivo (Soft Delete / Pausar producto)
  const handleToggleProductStatus = async (product: ProductItem) => {
    const nextStatus = !product.active;
    try {
      const res = await fetch(`/api/products/${product.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ active: nextStatus }),
      });

      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Error al actualizar estado.");

      toast.success(
        nextStatus
          ? `Producto "${product.name}" habilitado en la carta.`
          : `Producto "${product.name}" pausado (desactivado de la carta).`,
      );
      void loadData();
    } catch (error: unknown) {
      toast.error(messageFromError(error, "Error al cambiar estado."));
    }
  };

  // Confirmar eliminación / desactivación suave
  const handleConfirmDeactivate = async () => {
    if (!productToDeactivate) return;
    try {
      const res = await fetch(`/api/products/${productToDeactivate.id}`, {
        method: "DELETE",
      });
      const json = await res.json();
      if (!res.ok)
        throw new Error(json.error || "Error al desactivar producto.");

      toast.success(
        `Producto "${productToDeactivate.name}" marcado como inactivo.`,
      );
      setDeactivateModalOpen(false);
      setProductToDeactivate(null);
      void loadData();
    } catch (error: unknown) {
      toast.error(messageFromError(error, "No se pudo desactivar el producto."));
    }
  };

  // Filtrado de productos
  const filteredProducts = useMemo(() => {
    const filters: ProductFilters = {
      search, category: categoryFilter, status: statusFilter, stock: stockFilter,
      recipe: recipeFilter, type: typeFilter, minimumPrice, maximumPrice,
      minimumStock, maximumStock, minimumCost, maximumCost,
    };
    return products.filter((product) => matchesProductFilters(product, filters));
  }, [
    products,
    search,
    categoryFilter,
    statusFilter,
    stockFilter,
    recipeFilter,
    typeFilter,
    minimumPrice,
    maximumPrice,
    minimumStock,
    maximumStock,
    minimumCost,
    maximumCost,
  ]);

  // Métricas
  const metrics = useMemo(() => {
    const total = products.length;
    const active = products.filter((d) => d.active).length;
    const inactive = total - active;
    const withRecipe = products.filter(
      (d) => d.recipe && d.recipe.length > 0,
    ).length;
    return { total, active, inactive, withRecipe };
  }, [products]);

  const invalidPriceRange =
    minimumPrice !== "" &&
    maximumPrice !== "" &&
    Number(minimumPrice) > Number(maximumPrice);
  const invalidStockRange =
    minimumStock !== "" &&
    maximumStock !== "" &&
    Number(minimumStock) > Number(maximumStock);
  const invalidCostRange =
    minimumCost !== "" &&
    maximumCost !== "" &&
    Number(minimumCost) > Number(maximumCost);

  const handleOpenDeactivate = (product: ProductItem) => {
    setProductToDeactivate(product);
    setDeactivateModalOpen(true);
  };

  const columns: DataTableColumn<ProductItem>[] = [
    {
      key: "name",
      header: "Producto",
      width: "w-[26%]",
      sortable: true,
      sortValue: (product) => product.name,
      primary: {
        title: (product) => product.name,
        subtitle: (product) => product.description || undefined,
        enableIcon: false,
      },
    },
    {
      key: "category",
      header: "Categoría",
      width: "w-[9%]",
      sortable: true,
      sortValue: (product) => product.category,
      cell: renderProductCategory,
    },
    {
      key: "price",
      header: "Precio Venta",
      width: "w-[9%]",
      sortable: true,
      sortValue: (product) => product.price,
      cellClassName: "font-mono text-sm font-extrabold text-foreground",
      cell: (product) => `S/ ${product.price.toFixed(2)}`,
    },
    {
      key: "stock",
      header: "Stock",
      align: "right",
      width: "w-[8%]",
      sortable: true,
      sortValue: (product) => product.stock,
      cell: renderProductStock,
    },
    {
      key: "recipe",
      header: "Receta e Ingredientes",
      width: "w-[24%]",
      cell: renderProductRecipe,
    },
    {
      key: "cost",
      header: "Costo Estimado",
      width: "w-[10%]",
      sortable: true,
      sortValue: (product) => product.recipeCost,
      cell: renderProductCost,
    },
    {
      key: "status",
      header: "Disponibilidad",
      align: "center",
      width: "w-[9%]",
      sortable: true,
      sortValue: (product) => (product.active ? 1 : 0),
      cell: (product) => renderProductStatus(product, handleToggleProductStatus),
    },
    {
      key: "actions",
      header: "Acciones",
      align: "right",
      width: "w-[5%]",
      cell: (product) => renderProductActions(product, handleOpenEditModal, handleOpenDeactivate),
    },
  ];

  const productSaveLabel = getProductSaveLabel(saving, Boolean(editingProduct));

  return (
    <>
      <ModuleHeader
        title="Productos en carta"
        subtitle="Precio, receta con ingredientes por unidad y stock disponible"
        icon={ChefHat}
        iconClassName="bg-amber-100 text-amber-800"
        enableFilter
        filterOpen={filtersOpen}
        onFilterToggle={() => setFiltersOpen((open) => !open)}
        enableAddNew
        addNewLabel="Nuevo producto"
        onAddNew={handleOpenCreateModal}
      />

      <main className="flex-1 w-full min-w-0 p-4 sm:p-6 flex flex-col gap-5">
        {/* KPI Cards */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
          <StatCard
            layout="label-first"
            tone="neutral"
            icon={<UtensilsCrossed />}
            label="Total Productos"
            value={metrics.total}
          />
          <StatCard
            layout="label-first"
            tone="emerald"
            icon={<CheckCircle2 />}
            label="Activos en Carta"
            value={metrics.active}
            colorValue
          />
          <StatCard
            layout="label-first"
            tone="amber"
            icon={<AlertCircle />}
            label="Pausados / Inactivos"
            value={metrics.inactive}
            colorValue
          />
          <StatCard
            layout="label-first"
            tone="blue"
            icon={<Scale />}
            label="Con Receta (Escandallo)"
            value={metrics.withRecipe}
            colorValue
          />
        </div>

        {filtersOpen && (
          <AdvancedFilterBar
            search={search}
            onSearchChange={setSearch}
            searchPlaceholder="Buscar producto, descripción o ingrediente..."
            activeFilterCount={
              Number(categoryFilter !== "todos") +
              Number(statusFilter !== "todos") +
              Number(stockFilter !== "todos") +
              Number(recipeFilter !== "todos") +
              Number(typeFilter !== "todos") +
              Number(minimumPrice !== "") +
              Number(maximumPrice !== "") +
              Number(minimumStock !== "") +
              Number(maximumStock !== "") +
              Number(minimumCost !== "") +
              Number(maximumCost !== "")
            }
            hasActiveFilters={
              Boolean(search.trim()) ||
              categoryFilter !== "todos" ||
              statusFilter !== "todos" ||
              stockFilter !== "todos" ||
              recipeFilter !== "todos" ||
              typeFilter !== "todos" ||
              minimumPrice !== "" ||
              maximumPrice !== "" ||
              minimumStock !== "" ||
              maximumStock !== "" ||
              minimumCost !== "" ||
              maximumCost !== ""
            }
            onClear={() => {
              setSearch("");
              setCategoryFilter("todos");
              setStatusFilter("todos");
              setStockFilter("todos");
              setRecipeFilter("todos");
              setTypeFilter("todos");
              setMinimumPrice("");
              setMaximumPrice("");
              setMinimumStock("");
              setMaximumStock("");
              setMinimumCost("");
              setMaximumCost("");
            }}
            resultCount={filteredProducts.length}
            itemLabel={`de ${products.length} productos`}
          >
            <label className="flex min-w-36.25 flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Categoría
              <NativeSelect
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="h-9 rounded-lg text-xs"
              >
                <NativeSelectOption value="todos">Todas</NativeSelectOption>
                <NativeSelectOption value="pollos">Pollos</NativeSelectOption>
                <NativeSelectOption value="adicionales">
                  Guarniciones
                </NativeSelectOption>
                <NativeSelectOption value="bebidas">Bebidas</NativeSelectOption>
              </NativeSelect>
            </label>
            <label className="flex min-w-36.25 flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Estado
              <NativeSelect
                value={statusFilter}
                onChange={(e) =>
                  setStatusFilter(e.target.value as typeof statusFilter)
                }
                className="h-9 rounded-lg text-xs"
              >
                <NativeSelectOption value="todos">Todos</NativeSelectOption>
                <NativeSelectOption value="active">Activos</NativeSelectOption>
                <NativeSelectOption value="inactive">
                  Pausados
                </NativeSelectOption>
              </NativeSelect>
            </label>
            <label className="flex min-w-36.25 flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Stock
              <NativeSelect
                value={stockFilter}
                onChange={(e) =>
                  setStockFilter(e.target.value as typeof stockFilter)
                }
                className="h-9 rounded-lg text-xs"
              >
                <NativeSelectOption value="todos">
                  Cualquier stock
                </NativeSelectOption>
                <NativeSelectOption value="agotado">Agotado</NativeSelectOption>
                <NativeSelectOption value="bajo">
                  Stock bajo (1-5)
                </NativeSelectOption>
                <NativeSelectOption value="disponible">
                  Disponible
                </NativeSelectOption>
              </NativeSelect>
            </label>
            <label className="flex min-w-[145px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Receta
              <NativeSelect
                value={recipeFilter}
                onChange={(e) =>
                  setRecipeFilter(e.target.value as typeof recipeFilter)
                }
                className="h-9 rounded-lg text-xs"
              >
                <NativeSelectOption value="todos">Todas</NativeSelectOption>
                <NativeSelectOption value="con-receta">
                  Con receta
                </NativeSelectOption>
                <NativeSelectOption value="sin-receta">
                  Sin receta
                </NativeSelectOption>
              </NativeSelect>
            </label>
            <label className="flex min-w-36.25 flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Tipo
              <NativeSelect
                value={typeFilter}
                onChange={(e) =>
                  setTypeFilter(e.target.value as typeof typeFilter)
                }
                className="h-9 rounded-lg text-xs"
              >
                <NativeSelectOption value="todos">
                  Todos los tipos
                </NativeSelectOption>
                <NativeSelectOption value="FinishedProduct">
                  Producto terminado
                </NativeSelectOption>
                <NativeSelectOption value="RawMaterial">
                  Materia prima
                </NativeSelectOption>
              </NativeSelect>
            </label>
            <label className="flex min-w-[105px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Precio desde
              <Input
                type="number"
                min="0"
                step="0.10"
                value={minimumPrice}
                onChange={(e) => setMinimumPrice(e.target.value)}
                placeholder="S/ 0"
                className="h-9 rounded-lg text-xs"
              />
            </label>
            <label className="flex min-w-[105px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Precio hasta
              <Input
                type="number"
                min="0"
                step="0.10"
                value={maximumPrice}
                onChange={(e) => setMaximumPrice(e.target.value)}
                placeholder="S/ 100"
                className="h-9 rounded-lg text-xs"
              />
            </label>
            <label className="flex min-w-[105px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Stock desde
              <Input
                type="number"
                min="0"
                step="0.01"
                value={minimumStock}
                onChange={(e) => setMinimumStock(e.target.value)}
                placeholder="0"
                className="h-9 rounded-lg text-xs"
              />
            </label>
            <label className="flex min-w-[105px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Stock hasta
              <Input
                type="number"
                min="0"
                step="0.01"
                value={maximumStock}
                onChange={(e) => setMaximumStock(e.target.value)}
                placeholder="Máximo"
                className="h-9 rounded-lg text-xs"
              />
            </label>
            <label className="flex min-w-[105px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Costo desde
              <Input
                type="number"
                min="0"
                step="0.10"
                value={minimumCost}
                onChange={(e) => setMinimumCost(e.target.value)}
                placeholder="S/ 0"
                className="h-9 rounded-lg text-xs"
              />
            </label>
            <label className="flex min-w-[105px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Costo hasta
              <Input
                type="number"
                min="0"
                step="0.10"
                value={maximumCost}
                onChange={(e) => setMaximumCost(e.target.value)}
                placeholder="S/ 100"
                className="h-9 rounded-lg text-xs"
              />
            </label>
          </AdvancedFilterBar>
        )}

        {(invalidPriceRange || invalidStockRange || invalidCostRange) && (
          <p className="text-xs font-semibold text-amber-700">
            {invalidPriceRange &&
              "El precio mínimo no puede superar el precio máximo. "}
            {invalidStockRange &&
              "El stock mínimo no puede superar el stock máximo. "}
            {invalidCostRange &&
              "El costo mínimo no puede superar el costo máximo."}
          </p>
        )}

        {/* Tabla / Listado de Productos */}
        <DataTable
          columns={columns}
          rows={filteredProducts}
          rowKey={(product) => product.id}
          density="compact"
          tableClassName="w-full min-w-0 table-fixed"
          defaultSort={{ key: "name", direction: "asc" }}
          pageResetKey={`${search}|${categoryFilter}|${statusFilter}|${stockFilter}|${recipeFilter}|${typeFilter}|${minimumPrice}|${maximumPrice}|${minimumStock}|${maximumStock}|${minimumCost}|${maximumCost}`}
          pagination={{ defaultPageSize: 15, itemLabel: "productos" }}
          loading={loading}
          loadingMode="auto"
          rowClassName={(product) =>
            product.active ? undefined : "opacity-60"
          }
          emptyState={{
            icon: <UtensilsCrossed className="h-7 w-7" />,
            title:
              "No se encontraron productos que coincidan con los criterios de búsqueda.",
          }}
        />
      </main>

      {/* =================================================================== */}
      {/* MODAL: REGISTRAR / EDITAR PLATO CON INGREDIENTES */}
      {/* =================================================================== */}
      <Dialog open={modalOpen} onOpenChange={setModalOpen}>
        <DialogContent className="w-[96vw] sm:max-w-4xl max-h-[92vh] overflow-y-auto rounded-2xl p-5 sm:p-6 bg-card gap-4">
          <DialogHeader className="sticky top-0 z-10 -mx-5 -mt-5 sm:-mx-6 sm:-mt-6 px-5 pt-5 sm:px-6 sm:pt-6 pb-4 border-b border-border bg-card">
            <DialogTitle className="text-base font-bold text-foreground flex items-center gap-2">
              <ChefHat className="w-5 h-5 text-red-700" />
              <span>
                {editingProduct
                  ? "Editar Producto y Receta"
                  : "Registrar Nuevo Producto"}
              </span>
            </DialogTitle>
            <DialogDescription className="text-xs text-muted-foreground">
              Edita los datos de venta, la categoría detectada y la receta del producto.
            </DialogDescription>
            <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
              <span className="text-muted-foreground">Categoría:</span>
              <span className="rounded-full border border-rose-200 bg-rose-50 px-2.5 py-1 font-semibold capitalize text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">{formCategory}</span>
              <span className="text-muted-foreground">Se actualiza según el nombre y la descripción.</span>
            </div>
          </DialogHeader>

          <div className="flex flex-col gap-4 py-2">
            {/* Datos Básicos */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="product-name" className="block text-xs font-bold text-foreground mb-1">
                  Nombre del Producto <span className="text-red-500">*</span>
                </label>
                <Input
                  id="product-name"
                  type="text"
                  placeholder="Ej: 1/4 Pollo a la Brasa con Papas"
                  value={formName}
                  onChange={(e) => setFormName(e.target.value)}
                  className="text-xs h-9 rounded-xl"
                />
              </div>

              <div>
                <label htmlFor="product-price" className="block text-xs font-bold text-foreground mb-1">
                  Precio de Venta (S/) <span className="text-red-500">*</span>
                </label>
                <Input
                  id="product-price"
                  type="number"
                  step="0.10"
                  placeholder="24.00"
                  value={formPrice}
                  onChange={(e) => setFormPrice(e.target.value)}
                  className="text-xs h-9 rounded-xl font-mono"
                />
              </div>

              <div>
                <label htmlFor="product-type" className="block text-xs font-bold text-foreground mb-1">
                  Tipo de producto
                </label>
                <AdaptiveSelect
                  id="product-type"
                  value={formType}
                  onChange={(e) =>
                    setFormType(
                      e.target.value as "FinishedProduct" | "RawMaterial",
                    )
                  }
                  className="w-full text-xs h-9 rounded-xl border border-input bg-background px-3 focus:outline-none focus:ring-2 focus:ring-primary"
                >
                  <option value="FinishedProduct">Producto terminado</option>
                  <option value="RawMaterial">Materia prima</option>
                </AdaptiveSelect>
              </div>

              <div>
                <label htmlFor="product-unit" className="block text-xs font-bold text-foreground mb-1">
                  Unidad de medida
                </label>
                <Input
                  id="product-unit"
                  type="text"
                  placeholder="UND"
                  value={formUnit}
                  onChange={(e) => setFormUnit(e.target.value)}
                  className="text-xs h-9 rounded-xl font-mono uppercase"
                />
              </div>

              {editingProduct ? (
                <p className="sm:col-span-2 rounded-xl bg-muted/50 p-2.5 text-[11px] text-muted-foreground">
                  Stock actual:{" "}
                  <strong className="font-mono text-foreground">
                    {editingProduct.stock}
                  </strong>{" "}
                  {editingProduct.unitOfMeasure}. El stock sube por compra o
                  transformación y se corrige con un ajuste en{" "}
                  <strong>Kardex e Inventario</strong>.
                </p>
              ) : (
                <p className="sm:col-span-2 rounded-xl bg-muted/50 p-2.5 text-[11px] text-muted-foreground">
                  El producto nace con stock 0. Agrégalo con una compra, una
                  transformación o un ajuste en{" "}
                  <strong>Kardex e Inventario</strong>.
                </p>
              )}
            </div>

            <div>
              <label htmlFor="product-description" className="block text-xs font-bold text-foreground mb-1">
                Descripción / Notas de Carta (Opcional)
              </label>
              <textarea
                id="product-description"
                placeholder="Incluye papas fritas crocantes, ensalada fresca y salsas de la casa..."
                value={formDescription}
                onChange={(e) => setFormDescription(e.target.value)}
                rows={2}
                className="w-full text-xs rounded-xl border border-input bg-background p-2.5 focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>

            {/* SECCIÓN RECETA E INGREDIENTES */}
            <div className="border border-border/80 rounded-2xl p-4 bg-muted/30 flex flex-col gap-3">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-extrabold text-foreground flex items-center gap-1.5 uppercase tracking-wider">
                    <Scale className="w-4 h-4 text-primary" />
                    <span>
                      Ingredientes y Cantidades Requeridas (Escandallo)
                    </span>
                  </h4>
                  <p className="text-[11px] text-muted-foreground">
                    Ingredientes por 1 unidad: sirven para costear y son los que
                    consume una transformación (Compras → Transformación). La
                    venta descuenta el stock del propio producto.
                  </p>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={handleAddRecipeItem}
                  className="text-xs h-8 px-2.5 rounded-xl font-bold gap-1 bg-background hover:bg-muted cursor-pointer"
                >
                  <Plus className="w-3.5 h-3.5 text-primary" />
                  <span>Añadir Ingrediente</span>
                </Button>
              </div>

              {formRecipes.length === 0 ? (
                <div className="text-center py-6 border border-dashed border-border rounded-xl text-muted-foreground text-xs">
                  <p className="font-medium">
                    No se han vinculado ingredientes a este producto.
                  </p>
                  <p className="text-[11px] text-muted-foreground/80 mt-0.5">
                    Haga clic en &quot;Añadir Ingrediente&quot; para vincular
                    insumos del almacén con sus cantidades exactas.
                  </p>
                </div>
              ) : (
                <div className="flex flex-col gap-2">
                  {formRecipes.map((item, idx) => {
                    const selectedProduct = ingredients.find(
                      (s) => s.id === item.ingredientId,
                    );
                    const unitCost = selectedProduct
                      ? selectedProduct.averageCost ||
                        selectedProduct.lastCost ||
                        0
                      : 0;
                    const lineCost = item.quantityRequired * unitCost;

                    return (
                      <div
                        key={item.key}
                        className="flex flex-col sm:flex-row sm:items-center gap-2 p-2.5 rounded-xl bg-background border border-border"
                      >
                        {/* Selector de Insumo */}
                        <div className="flex-1 min-w-[200px]">
                          <label htmlFor={`recipe-ingredient-${item.key}`} className="text-[10px] font-bold text-muted-foreground block mb-0.5">
                            Ingrediente #{idx + 1}
                          </label>
                          <AdaptiveSelect
                            id={`recipe-ingredient-${item.key}`}
                            value={item.ingredientId}
                            onChange={(e) =>
                              handleUpdateRecipeItem(
                                idx,
                                "ingredientId",
                                Number(e.target.value),
                              )
                            }
                            className="w-full text-xs h-8 rounded-lg border border-input bg-background px-2 focus:outline-none focus:ring-1 focus:ring-primary"
                          >
                            {ingredients.map((s) => (
                              <option key={s.id} value={s.id}>
                                {s.name} ({s.unitOfMeasure}) — Stock:{" "}
                                {s.currentStock}
                              </option>
                            ))}
                          </AdaptiveSelect>
                        </div>

                        {/* Cantidad requerida */}
                        <div className="w-28">
                          <label htmlFor={`recipe-quantity-${item.key}`} className="text-[10px] font-bold text-muted-foreground block mb-0.5">
                            Cantidad ({selectedProduct?.unitOfMeasure || "und"})
                          </label>
                          <Input
                            id={`recipe-quantity-${item.key}`}
                            type="number"
                            step="0.0001"
                            min="0.0001"
                            value={item.quantityRequired}
                            onChange={(e) =>
                              handleUpdateRecipeItem(
                                idx,
                                "quantityRequired",
                                Number(e.target.value),
                              )
                            }
                            className="text-xs h-8 rounded-lg font-mono"
                          />
                        </div>

                        {/* Costo de la línea */}
                        <div className="w-24 text-right">
                          <span className="text-[10px] font-bold text-muted-foreground block mb-0.5">
                            Costo Insumo
                          </span>
                          <span className="font-mono text-xs font-semibold text-foreground">
                            S/ {lineCost.toFixed(2)}
                          </span>
                        </div>

                        {/* Botón quitar */}
                        <button
                          type="button"
                          onClick={() => handleRemoveRecipeItem(idx)}
                          className="p-1.5 rounded-lg text-muted-foreground hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 cursor-pointer self-end sm:self-center"
                          title="Quitar ingrediente"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Resumen de Costeo de Receta */}
              {formRecipes.length > 0 && (
                <div className="flex items-center justify-between pt-2 border-t border-border/80 text-xs font-bold text-foreground">
                  <span className="flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-amber-500" />
                    <span>Costo Estimado de Producción:</span>
                    <span className="font-mono text-primary font-extrabold">
                      S/ {calculatedFormRecipeCost.toFixed(2)}
                    </span>
                  </span>
                  {Number(formPrice) > 0 && (
                    <span
                      className={`font-semibold ${
                        estimatedFormMargin >= 0
                          ? "text-emerald-600"
                          : "text-rose-600"
                      }`}
                    >
                      Margen Bruto Estimado: {estimatedFormMargin}%
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>

          <DialogFooter className="sticky bottom-0 -mx-5 -mb-5 sm:-mx-6 sm:-mb-6 px-5 py-4 sm:px-6 border-t border-border bg-card flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setModalOpen(false)}
              disabled={saving}
              className="text-xs font-semibold rounded-xl"
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              onClick={handleSaveProduct}
              disabled={saving}
              className="bg-red-700 hover:bg-red-800 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 shadow-xs cursor-pointer"
            >
              <ChefHat className="w-3.5 h-3.5" />
              <span>
                {productSaveLabel}
              </span>
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* =================================================================== */}
      {/* MODAL: CONFIRMAR DESACTIVACIÓN (SOFT DELETE) */}
      {/* =================================================================== */}
      <Dialog open={deactivateModalOpen} onOpenChange={setDeactivateModalOpen}>
        <DialogContent className="w-[95vw] sm:max-w-md rounded-2xl p-5 bg-card">
          <DialogHeader className="pb-2 border-b border-border">
            <DialogTitle className="text-sm font-bold text-foreground flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-rose-600" />
              <span>Pausar / Desactivar Producto</span>
            </DialogTitle>
          </DialogHeader>

          <div className="py-3 text-xs text-muted-foreground flex flex-col gap-2">
            <p>
              ¿Está seguro de que desea retirar el producto{" "}
              <strong className="text-foreground">
                &quot;{productToDeactivate?.name}&quot;
              </strong>{" "}
              de la carta?
            </p>
            <p className="bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 p-2.5 rounded-xl text-amber-800 dark:text-amber-200">
              ℹ️ El producto se marcará como <strong>Inactivo</strong>. No se
              eliminarán sus registros contables ni las ventas pasadas donde fue
              consumido, pero no aparecerá en el salón para nuevos pedidos.
            </p>
          </div>

          <DialogFooter className="flex gap-2 pt-2 border-t border-border">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setDeactivateModalOpen(false)}
              className="text-xs font-semibold rounded-xl"
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              onClick={handleConfirmDeactivate}
              className="bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold rounded-xl shadow-xs cursor-pointer"
            >
              Confirmar Desactivación
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
