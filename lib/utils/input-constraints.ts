/** Identifiers stay strings so leading zeroes are preserved. */
export function sanitizeDigits(value: string): string {
  return value.replace(/[^0-9]/g, "");
}

export function sanitizePhone(value: string): string {
  return (value.startsWith("+") ? "+" : "") + sanitizeDigits(value);
}

export function isValidOptionalPhone(value: unknown): boolean {
  return (
    value === undefined ||
    value === null ||
    (typeof value === "string" && (value.trim() === "" || /^\+?[0-9]+$/.test(value.trim())))
  );
}
