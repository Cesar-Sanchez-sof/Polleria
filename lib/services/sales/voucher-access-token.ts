import { createCipheriv, createDecipheriv, createHash, randomBytes } from "node:crypto";

function encryptionKey(): Buffer {
  const secret = process.env.SESSION_SECRET;
  if (!secret || secret.length < 32) {
    throw new Error("SESSION_SECRET debe tener al menos 32 caracteres para proteger comprobantes.");
  }
  return createHash("sha256").update(`voucher-access:${secret}`).digest();
}

/** Identificador opaco, autenticado y vinculado al usuario que recibió el enlace. */
export function createVoucherAccessToken(invoiceId: number, userId: number): string {
  if (
    !Number.isSafeInteger(invoiceId) ||
    invoiceId <= 0 ||
    !Number.isSafeInteger(userId) ||
    userId <= 0
  ) {
    throw new Error("Identificador de comprobante o usuario inválido.");
  }
  const iv = randomBytes(12);
  const cipher = createCipheriv("aes-256-gcm", encryptionKey(), iv);
  cipher.setAAD(Buffer.from(String(userId)));
  const encrypted = Buffer.concat([cipher.update(String(invoiceId), "utf8"), cipher.final()]);
  return Buffer.concat([iv, encrypted, cipher.getAuthTag()]).toString("base64url");
}

export function readVoucherAccessToken(token: string, userId: number): number | null {
  if (!/^[A-Za-z0-9_-]{39,120}$/.test(token) || !Number.isSafeInteger(userId) || userId <= 0)
    return null;
  try {
    const data = Buffer.from(token, "base64url");
    if (data.length < 29 || data.toString("base64url") !== token) return null;
    const decipher = createDecipheriv("aes-256-gcm", encryptionKey(), data.subarray(0, 12));
    decipher.setAAD(Buffer.from(String(userId)));
    decipher.setAuthTag(data.subarray(-16));
    const id = Number(
      Buffer.concat([decipher.update(data.subarray(12, -16)), decipher.final()]).toString("utf8"),
    );
    return Number.isSafeInteger(id) && id > 0 ? id : null;
  } catch {
    return null;
  }
}
