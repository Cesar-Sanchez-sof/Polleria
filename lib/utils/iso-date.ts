/**
 * Conversión entre fechas ISO puras ("YYYY-MM-DD", como las guarda el servidor)
 * y objetos Date locales para el calendario. Se usa la hora local del navegador
 * a propósito: así el día mostrado nunca se corre por la zona horaria.
 */

const ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/;

/** "2026-12-10" → Date local; undefined si el texto no es una fecha real (p. ej. 2026-02-31). */
export function isoToLocalDate(iso: string): Date | undefined {
  const match = ISO_DATE.exec(iso);
  if (!match) return undefined;
  const [year, month, day] = [Number(match[1]), Number(match[2]), Number(match[3])];
  const date = new Date(year, month - 1, day);
  const isReal =
    date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day;
  return isReal ? date : undefined;
}

/** Date local → "YYYY-MM-DD". */
export function localDateToIso(date: Date): string {
  const year = String(date.getFullYear()).padStart(4, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

/** "2026-12-10" → "10 dic 2026" (vacío si no es una fecha válida). */
export function formatIsoShortEs(iso: string): string {
  const date = isoToLocalDate(iso);
  if (!date) return "";
  return new Intl.DateTimeFormat("es-PE", { day: "2-digit", month: "short", year: "numeric" })
    .format(date)
    .replaceAll(".", "");
}

/** "2026-12-10" → "10/12/2026" (vacío si no es una fecha válida). */
export function isoToDisplay(iso: string): string {
  const date = isoToLocalDate(iso);
  if (!date) return "";
  const day = String(date.getDate()).padStart(2, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  return `${day}/${month}/${String(date.getFullYear()).padStart(4, "0")}`;
}

/** Máscara DD/MM/AAAA: deja solo dígitos (máx. 8) y agrega las barras mientras se escribe. */
export function maskDisplayDate(raw: string): string {
  const digits = raw.replace(/\D/g, "").slice(0, 8);
  if (digits.length <= 2) return digits;
  if (digits.length <= 4) return `${digits.slice(0, 2)}/${digits.slice(2)}`;
  return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4)}`;
}

/** "10/12/2026" → "2026-12-10"; undefined si está incompleta o la fecha no existe (p. ej. 31/02/2026). */
export function displayToIso(text: string): string | undefined {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(text);
  if (!match) return undefined;
  const iso = `${match[3]}-${match[2]}-${match[1]}`;
  return isoToLocalDate(iso) ? iso : undefined;
}
