"use client";

import {
  AlertTriangle,
  ArrowRight,
  Edit2,
  Package,
  Plus,
  Power,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useRouter } from "next/navigation";
import React, { useState } from "react";
import { toast } from "sonner";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { RowActions } from "@/components/shared/RowActions";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Spinner } from "@/components/ui/spinner";
import {
  deleteTransformationRecipe,
  toggleTransformationRecipe,
} from "@/lib/services/purchases/transformation";
import { errorMessage } from "@/lib/utils/error-message";
import { RecipeDialog, RecipeProductItem, TransformationRecipeItem } from "./RecipeDialog";

interface RecipesTabProps {
  recipes: TransformationRecipeItem[];
  products: RecipeProductItem[];
}

export function RecipesTab({ recipes, products }: RecipesTabProps) {
  const router = useRouter();
  const [recipeDialogOpen, setRecipeDialogOpen] = useState(false);
  const [selectedRecipeToEdit, setSelectedRecipeToEdit] = useState<TransformationRecipeItem | null>(
    null,
  );
  const [togglingId, setTogglingId] = useState<number | null>(null);
  const [recipeToDelete, setRecipeToDelete] = useState<TransformationRecipeItem | null>(null);
  const [deleting, setDeleting] = useState(false);

  const handleOpenCreate = () => {
    setSelectedRecipeToEdit(null);
    setRecipeDialogOpen(true);
  };

  const handleOpenEdit = (recipe: TransformationRecipeItem) => {
    setSelectedRecipeToEdit(recipe);
    setRecipeDialogOpen(true);
  };

  const handleToggleActive = async (recipe: TransformationRecipeItem) => {
    setTogglingId(recipe.id);
    try {
      await toggleTransformationRecipe(recipe.productId, !recipe.active);
      toast.success(`Receta ${!recipe.active ? "activada" : "desactivada"} exitosamente`);
      router.refresh();
    } catch (err: unknown) {
      toast.error(errorMessage(err, "Error al cambiar estado de la receta"));
    } finally {
      setTogglingId(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!recipeToDelete) return;
    setDeleting(true);
    try {
      await deleteTransformationRecipe(recipeToDelete.productId);
      toast.success("Receta eliminada exitosamente");
      setRecipeToDelete(null);
      router.refresh();
    } catch (err: unknown) {
      toast.error(errorMessage(err, "Error al eliminar la receta"));
    } finally {
      setDeleting(false);
    }
  };

  const columns: DataTableColumn<TransformationRecipeItem>[] = [
    {
      key: "produced",
      header: "Producto Terminado (Resultado)",
      width: "min-w-[220px]",
      sortable: true,
      sortValue: (r) => r.product.name,
      primary: { title: (r) => r.product.name, icon: <Sparkles />, iconTone: "emerald" },
    },
    {
      key: "formula",
      header: "Ingredientes por 1 unidad",
      width: "min-w-[320px]",
      cell: (r) => (
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          {r.ingredients.map((i) => (
            <span
              key={i.id}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200/80 bg-slate-50 px-2.5 py-1 shadow-2xs dark:border-slate-800 dark:bg-slate-900"
            >
              <Package className="h-3 w-3 shrink-0 text-rose-600" />
              <span className="font-medium text-foreground">{i.ingredient.name}</span>
              <span className="font-mono font-bold text-rose-700 dark:text-rose-400">
                {i.quantityRequired} {i.ingredient.unitOfMeasure}
              </span>
            </span>
          ))}
          <ArrowRight className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
          <span className="font-mono font-bold text-emerald-700 dark:text-emerald-400">
            1 {r.product.unitOfMeasure}
          </span>
        </div>
      ),
    },
    {
      key: "status",
      header: "Estado",
      align: "center",
      width: "w-28",
      sortable: true,
      sortValue: (r) => (r.active ? 1 : 0),
      cell: (r) => (
        <StatusBadge tone={r.active ? "success" : "neutral"} size="sm">
          {r.active ? "Activa" : "Inactiva"}
        </StatusBadge>
      ),
    },
    {
      key: "actions",
      header: "Acciones",
      align: "right",
      width: "w-36",
      cell: (r) => {
        const isToggling = togglingId === r.id;
        const canDelete = r.timesUsed === undefined || r.timesUsed === 0;
        return (
          <RowActions
            size="sm"
            actions={[
              {
                key: "edit",
                label: "Editar receta",
                icon: <Edit2 />,
                onClick: () => handleOpenEdit(r),
              },
              {
                key: "toggle",
                label: r.active ? "Desactivar receta" : "Activar receta",
                icon: isToggling ? <Spinner /> : <Power />,
                tone: r.active ? "amber" : "emerald",
                disabled: isToggling,
                onClick: () => handleToggleActive(r),
              },
              {
                key: "delete",
                label: "Eliminar receta",
                icon: <Trash2 />,
                tone: "rose",
                hidden: !canDelete,
                onClick: () => setRecipeToDelete(r),
              },
            ]}
          />
        );
      },
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-card border rounded-lg p-4">
        <div>
          <h3 className="text-base font-semibold flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-amber-500" />
            Recetas de Producción Configuradas
          </h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Define los ingredientes de cada producto terminado para producirlo por lote.
          </p>
        </div>

        <Button
          onClick={handleOpenCreate}
          size="sm"
          className="h-8 text-xs flex items-center gap-1.5"
        >
          <Plus className="h-3.5 w-3.5" /> Nueva Receta
        </Button>
      </div>

      <DataTable
        columns={columns}
        rows={recipes}
        rowKey={(r) => r.productId}
        pagination={{ defaultPageSize: 15, itemLabel: "recetas" }}
        emptyState={{
          icon: <Sparkles className="h-7 w-7" />,
          title: "No hay recetas de transformación configuradas.",
          description: 'Pulsa "Nueva Receta" para crear la primera.',
        }}
      />

      <RecipeDialog
        open={recipeDialogOpen}
        onOpenChange={setRecipeDialogOpen}
        products={products}
        usedProductIds={recipes.map((r) => r.productId)}
        recipeToEdit={selectedRecipeToEdit}
      />

      {/* Diálogo de Confirmación para Eliminar Receta */}
      <Dialog open={!!recipeToDelete} onOpenChange={(open) => !open && setRecipeToDelete(null)}>
        <DialogContent className="sm:max-w-[420px]">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-destructive">
              <AlertTriangle className="h-5 w-5" />
              Eliminar Receta de Producción
            </DialogTitle>
            <DialogDescription>
              ¿Estás seguro de eliminar esta receta? Esta acción no se puede deshacer.
            </DialogDescription>
          </DialogHeader>

          {recipeToDelete && (
            <div className="bg-muted/40 p-3 rounded-md text-xs space-y-1.5 border">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Producto Terminado:</span>
                <span className="font-semibold text-foreground">
                  {recipeToDelete.product.name} ({recipeToDelete.product.unitOfMeasure})
                </span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-muted-foreground">Ingredientes:</span>
                <span className="font-semibold font-mono text-right">
                  {recipeToDelete.ingredients
                    .map(
                      (i) =>
                        `${i.quantityRequired} ${i.ingredient.unitOfMeasure} ${i.ingredient.name}`,
                    )
                    .join(" + ")}
                </span>
              </div>
            </div>
          )}

          <DialogFooter className="gap-2 sm:gap-0 mt-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setRecipeToDelete(null)}
              disabled={deleting}
            >
              Cancelar
            </Button>
            <Button
              type="button"
              variant="destructive"
              size="sm"
              onClick={handleConfirmDelete}
              disabled={deleting}
              className="flex items-center gap-1.5"
            >
              {deleting ? (
                <>
                  <Spinner className="h-3.5 w-3.5" /> Eliminando...
                </>
              ) : (
                <>
                  <Trash2 className="h-3.5 w-3.5" /> Eliminar Definitivamente
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
