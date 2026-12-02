export const PERSON_NAME_PATTERN = /^[\p{L}\p{M}]+(?:[ '\u2019-][\p{L}\p{M}]+)*$/u;

export function sanitizePersonName(value: string): string {
  return value.replace(/[^\p{L}\p{M} '\u2019-]/gu, "");
}
