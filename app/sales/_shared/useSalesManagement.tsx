"use client";

import { createSalesManagementActions } from "./controller/salesManagementActions";
import { useSalesManagementViews } from "./controller/salesManagementViews";
import { useSalesManagementSelectors } from "./controller/useSalesManagementSelectors";
import { useSalesManagementState } from "./controller/useSalesManagementState";

export function useSalesManagement() {
  const state = useSalesManagementState();
  const selectors = useSalesManagementSelectors(state);
  const actions = createSalesManagementActions(state, selectors);
  const views = useSalesManagementViews(state, selectors, actions);

  return { ...state, ...selectors, ...actions, ...views };
}

export type SalesManagementController = ReturnType<typeof useSalesManagement>;
