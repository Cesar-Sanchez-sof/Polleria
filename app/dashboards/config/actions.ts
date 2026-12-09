"use server";

import { revalidatePath } from "next/cache";
import { currentSession } from "@/lib/auth/current-session";
import { getDashboardAccess } from "@/lib/services/dashboards/dashboard-access.service";
import {
  type CreateDashboardData,
  createDashboard,
  createSection,
  createShareLink,
  type DashboardWidgetInput,
  deleteDashboards,
  deleteSections,
  deleteShareLinks,
  duplicateDashboard,
  reorderSections,
  toggleDashboardPublished,
  toggleShareLinkActive,
  type UpdateDashboardData,
  updateDashboard,
  updateDashboardWidgets,
  updateSection,
} from "@/lib/services/settings/dashboard.service";
import { errorMessage } from "@/lib/utils/error-message";

// ============================================================================
// Server Actions para Secciones
// ============================================================================

export async function createSectionAction(name: string, order?: number) {
  try {
    const section = await createSection(name, order);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/secciones");
    return { success: true, data: section };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al crear sección") };
  }
}

export async function updateSectionAction(id: string, name: string) {
  try {
    const section = await updateSection(id, name);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/secciones");
    return { success: true, data: section };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al actualizar sección") };
  }
}

export async function reorderSectionsAction(sectionOrders: { id: string; order: number }[]) {
  try {
    await reorderSections(sectionOrders);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/secciones");
    return { success: true };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al reordenar secciones") };
  }
}

export async function deleteSectionsAction(ids: string[]) {
  try {
    const count = await deleteSections(ids);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/secciones");
    return { success: true, count };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al eliminar secciones") };
  }
}

// ============================================================================
// Server Actions para Tableros
// ============================================================================

export async function createDashboardAction(data: CreateDashboardData) {
  try {
    const dashboard = await createDashboard(data);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/tableros");
    return { success: true, data: dashboard };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al crear tablero") };
  }
}

export async function updateDashboardAction(id: string, data: UpdateDashboardData) {
  try {
    const dashboard = await updateDashboard(id, data);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/tableros");
    return { success: true, data: dashboard };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al actualizar tablero") };
  }
}

export async function toggleDashboardPublishedAction(id: string, isPublished: boolean) {
  try {
    const dashboard = await toggleDashboardPublished(id, isPublished);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/tableros");
    return { success: true, data: dashboard };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al cambiar estado") };
  }
}

export async function duplicateDashboardAction(id: string, userId: number = 1) {
  try {
    const duplicated = await duplicateDashboard(id, userId);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/tableros");
    return { success: true, data: duplicated };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al duplicar tablero") };
  }
}

export async function deleteDashboardsAction(ids: string[]) {
  try {
    const count = await deleteDashboards(ids);
    revalidatePath("/dashboards");
    revalidatePath("/dashboards/config/tableros");
    return { success: true, count };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al eliminar tableros") };
  }
}

// ============================================================================
// Server Actions para Enlaces Compartidos
// ============================================================================

export async function createShareLinkAction(dashboardId: string, name: string, userId: number = 1) {
  try {
    const link = await createShareLink(dashboardId, name, userId);
    revalidatePath("/dashboards/config/enlaces");
    return { success: true, data: link };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al crear enlace") };
  }
}

export async function toggleShareLinkActiveAction(id: string, isActive: boolean) {
  try {
    const link = await toggleShareLinkActive(id, isActive);
    revalidatePath("/dashboards/config/enlaces");
    return { success: true, data: link };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al cambiar estado") };
  }
}

export async function deleteShareLinksAction(ids: string[]) {
  try {
    const count = await deleteShareLinks(ids);
    revalidatePath("/dashboards/config/enlaces");
    return { success: true, count };
  } catch (error: unknown) {
    return { success: false, error: errorMessage(error, "Error al eliminar enlaces") };
  }
}

// ============================================================================
// Server Action para Guardar Widgets de un Tablero
// ============================================================================

export async function updateDashboardWidgetsAction(
  dashboardId: string,
  widgetsData: DashboardWidgetInput[],
) {
  try {
    // Verificar autenticación y permiso de edición
    const session = await currentSession();
    if (!session) return { success: false, error: "No autenticado" };
    const access = await getDashboardAccess(session.userId, dashboardId);
    if (!access.canEdit) return { success: false, error: "Sin permiso para editar este tablero" };

    const { z } = await import("zod");
    const { widgetConfigSchema } = await import("@/lib/dashboards/widget-schema");

    const serverWidgetInputSchema = z.object({
      id: z.string().optional(),
      title: z.string(),
      type: z.string(),
      metricKey: z.string(),
      x: z.number().int().nonnegative().optional().default(0),
      y: z.number().int().nonnegative().optional().default(0),
      w: z.number().int().positive().optional().default(4),
      h: z.number().int().positive().optional().default(2),
      config: widgetConfigSchema.optional(),
    });

    const validated = z.array(serverWidgetInputSchema).parse(widgetsData);
    const updated = await updateDashboardWidgets(
      dashboardId,
      validated as unknown as DashboardWidgetInput[],
    );
    revalidatePath("/dashboards");
    revalidatePath(`/dashboards/${dashboardId}`);
    revalidatePath(`/dashboards/${dashboardId}/edit`);
    return { success: true, data: updated };
  } catch (error: unknown) {
    const message =
      error instanceof Error ? error.message : "Error al actualizar los widgets del tablero";
    return {
      success: false,
      error: message,
    };
  }
}

// ============================================================================
// Server Action para Subida de Imágenes de Dashboards a S3
// ============================================================================

export async function uploadDashboardImageAction(formData: FormData) {
  try {
    const file = formData.get("file") as File | null;
    if (!file) {
      return { success: false, error: "No se seleccionó ningún archivo de imagen" };
    }

    const bytes = await file.arrayBuffer();
    const buffer = Buffer.from(bytes);
    const contentType = file.type || "image/png";
    const filename = file.name || "dashboard-image.png";

    const { uploadDashboardImage } = await import("@/lib/services/integrations/s3-storage.service");
    const result = await uploadDashboardImage(filename, buffer, contentType);

    return {
      success: true,
      url: result.publicUrl,
      s3Key: result.s3Key,
    };
  } catch (error: unknown) {
    const message =
      error instanceof Error ? error.message : "Error al subir la imagen al almacenamiento S3";
    return {
      success: false,
      error: message,
    };
  }
}
