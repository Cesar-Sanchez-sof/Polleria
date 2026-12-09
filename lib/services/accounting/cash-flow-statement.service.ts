/**
 * Frontend service for Estado de Flujos de Efectivo (NIC 7 / PCGE 2019).
 *
 * Replica el patrón de `balance-sheet.service.ts`: `getJson` de `lib/services/http.ts`,
 * helpers `formatPen`/`formatCutOffDate` reutilizados y `ApiError` re-exportado.
 */

import type { CashFlowStatementResult } from "@/lib/accounting/cash-flow-statement";
import { getJson } from "@/lib/services/http";

export type {
  CashFlowStatementParams,
  CashFlowStatementResult,
} from "@/lib/accounting/cash-flow-statement";
export { formatCutOffDate, formatPen } from "@/lib/services/accounting/balance-sheet.service";
export { ApiError } from "@/lib/services/http";

const BASE_URL = "/api/cash-flow-statement";

export interface CashFlowStatementFilter {
  from: string;
  to: string;
}

export function buildCashFlowQuery(filter: CashFlowStatementFilter): string {
  const params = new URLSearchParams();
  params.set("desde", filter.from);
  params.set("hasta", filter.to);
  return params.toString();
}

/** Fetches the cash flow statement for the given period (YYYY-MM-DD, inclusive). */
export async function getCashFlowStatement(
  filter: CashFlowStatementFilter,
): Promise<CashFlowStatementResult> {
  return getJson<CashFlowStatementResult>(`${BASE_URL}?${buildCashFlowQuery(filter)}`);
}
