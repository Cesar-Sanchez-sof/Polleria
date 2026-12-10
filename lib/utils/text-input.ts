/**
 * Texto libre restringido a letras (con tildes y ñ), números y espacios.
 * Se usa en observaciones de platos y motivos de cancelación.
 */

const NOT_ALLOWED_CHARS = /[^\p{L}\p{N} ]/gu;
const ALLOWED_TEXT = /^[\p{L}\p{N} ]*$/u;

export const ALPHANUMERIC_RULE_HINT = "Solo letras y números";

/** Elimina cualquier carácter que no sea letra, número o espacio (también aplica al pegar texto). */
export function sanitizeAlphanumericText(value: string): string {
  return value.replace(NOT_ALLOWED_CHARS, "");
}

/** Prefijo que el sistema antepone a la nota de la comanda, p. ej. "[Mesas unidas: 2, 3] - ". Se lee después, no se debe alterar. */
const SYSTEM_NOTE_PREFIX = /^\[(?:Mesas unidas|Anexa a Mesa)[^\]]*\](?: - )?/;

/** Como `sanitizeAlphanumericText`, pero respeta el prefijo `[Mesas unidas: …]` que genera el sistema. */
export function sanitizeOrderNote(value: string): string {
  const prefix = SYSTEM_NOTE_PREFIX.exec(value)?.[0] ?? "";
  return prefix + sanitizeAlphanumericText(value.slice(prefix.length));
}

export function isAlphanumericText(value: string): boolean {
  return ALLOWED_TEXT.test(value);
}
