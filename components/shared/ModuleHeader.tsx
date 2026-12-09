import type { LucideIcon } from "lucide-react";
import { Plus, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";
import { AdvancedFilterToggle } from "@/components/shared/AdvancedFilterToggle";
import { ModuleHeaderClock } from "@/components/shared/ModuleHeaderClock";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface ModuleHeaderProps {
  title: string;
  subtitle: string;
  icon: LucideIcon;
  /** Tailwind classes for the icon container (background + icon color). */
  iconClassName?: string;
  /** Optional classes for the header container. */
  className?: string;
  /** Keeps the header fixed above the page; disable inside persistent layouts. */
  fixed?: boolean;
  /** Shows the current local time before the standard header actions. */
  enableRealTime?: boolean;
  /** Shows the standard filter button when the current view supports filters. */
  enableFilter?: boolean;
  filterOpen?: boolean;
  onFilterToggle?: () => void;
  /** Shows the standard reload button when the view can refresh its data. */
  enableRefresh?: boolean;
  refreshing?: boolean;
  refreshDisabled?: boolean;
  onRefresh?: () => void | Promise<void>;
  /** Shows the standard create button for the module. */
  enableAddNew?: boolean;
  addNewLabel?: string;
  addingNew?: boolean;
  addNewDisabled?: boolean;
  onAddNew?: () => void | Promise<void>;
  /** Main action, rendered in its own slot before secondary children. */
  primaryButton?: ReactNode;
  children?: ReactNode;
}

/**
 * Fixed top header shared across all application views.
 */
export function ModuleHeader({
  title,
  subtitle,
  icon: Icon,
  iconClassName = "bg-red-100 text-red-700",
  className,
  fixed = true,
  enableRealTime = false,
  enableFilter = false,
  filterOpen = false,
  onFilterToggle,
  enableRefresh = false,
  refreshing = false,
  refreshDisabled = false,
  onRefresh,
  enableAddNew = false,
  addNewLabel = "Nuevo",
  addingNew = false,
  addNewDisabled = false,
  onAddNew,
  primaryButton,
  children,
}: Readonly<ModuleHeaderProps>) {
  return (
    <div className={fixed ? "h-[65px] shrink-0 sm:h-[73px]" : undefined}>
      <header
        className={cn(
          fixed ? "fixed inset-x-0 top-0 md:left-64" : "sticky top-0",
          "z-30 bg-background/90 backdrop-blur-md border-b border-border pl-12 pr-3 sm:px-6 py-3 sm:py-4 flex items-center justify-between shadow-xs",
          className,
        )}
      >
        <div className="flex items-center gap-3 min-w-0">
          <div
            className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${iconClassName}`}
          >
            <Icon className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h1 className="text-base font-bold text-foreground leading-tight truncate">{title}</h1>
            <p className="text-xs text-muted-foreground truncate">{subtitle}</p>
          </div>
        </div>

        {enableRealTime ||
        enableFilter ||
        enableRefresh ||
        enableAddNew ||
        primaryButton ||
        children ? (
          <div className="flex items-center gap-2 shrink-0">
            {enableRealTime ? <ModuleHeaderClock /> : null}
            {enableFilter && onFilterToggle ? (
              <AdvancedFilterToggle open={filterOpen} onToggle={onFilterToggle} />
            ) : null}
            {enableRefresh ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void onRefresh?.()}
                disabled={refreshing || refreshDisabled || !onRefresh}
                aria-label="Actualizar datos"
                title="Actualizar datos"
                className="h-9 w-9 rounded-lg border-border bg-white p-0 text-foreground shadow-xs hover:bg-muted dark:bg-background"
              >
                <RefreshCw className={cn("h-3.5 w-3.5", refreshing && "animate-spin")} />
              </Button>
            ) : null}
            {children}
            {primaryButton}
            {enableAddNew ? (
              <Button
                type="button"
                size="sm"
                onClick={() => void onAddNew?.()}
                disabled={addingNew || addNewDisabled || !onAddNew}
                className="h-9 gap-1.5 rounded-lg px-3 text-xs font-semibold"
              >
                <Plus className={cn("h-3.5 w-3.5", addingNew && "animate-pulse")} />
                <span>{addingNew ? "Creando…" : addNewLabel}</span>
              </Button>
            ) : null}
          </div>
        ) : null}
      </header>
    </div>
  );
}

/** @deprecated Prefer ModuleHeader */
export const RestaurantHeader = ModuleHeader;
