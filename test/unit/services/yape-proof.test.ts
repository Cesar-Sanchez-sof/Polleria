import * as fs from "node:fs";
import * as path from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  decodeProofImage,
  readPaymentProof,
  uploadPaymentProofToS3,
} from "@/lib/services/integrations/s3-storage.service";

const JPEG_BYTES = Buffer.concat([Buffer.from([0xff, 0xd8, 0xff, 0xe0]), Buffer.alloc(32, 7)]);
const PNG_BYTES = Buffer.concat([
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
  Buffer.alloc(32, 7),
]);
const WEBP_BYTES = Buffer.concat([
  Buffer.from("RIFF", "ascii"),
  Buffer.from([1, 0, 0, 0]),
  Buffer.from("WEBP", "ascii"),
  Buffer.alloc(32, 7),
]);

const toDataUrl = (mime: string, bytes: Buffer) =>
  `data:${mime};base64,${bytes.toString("base64")}`;

describe("decodeProofImage", () => {
  it("acepta JPG, PNG y WEBP cuyo contenido coincide con el formato", () => {
    expect(decodeProofImage(toDataUrl("image/jpeg", JPEG_BYTES))?.ext).toBe("jpg");
    expect(decodeProofImage(toDataUrl("image/png", PNG_BYTES))?.ext).toBe("png");
    expect(decodeProofImage(toDataUrl("image/webp", WEBP_BYTES))?.ext).toBe("webp");
  });

  it("rechaza un contenido que no es una imagen aunque declare image/jpeg", () => {
    const html = Buffer.from("<script>alert(1)</script>".padEnd(40, " "));

    expect(decodeProofImage(toDataUrl("image/jpeg", html))).toBeNull();
  });

  it("rechaza tipos no permitidos y cadenas que no son data URL", () => {
    expect(decodeProofImage(toDataUrl("image/svg+xml", JPEG_BYTES))).toBeNull();
    expect(decodeProofImage(toDataUrl("text/html", JPEG_BYTES))).toBeNull();
    expect(decodeProofImage("hola")).toBeNull();
    expect(decodeProofImage("")).toBeNull();
  });

  it("rechaza imágenes demasiado pequeñas para ser reales", () => {
    expect(decodeProofImage(toDataUrl("image/jpeg", Buffer.from([0xff, 0xd8, 0xff])))).toBeNull();
  });
});

describe("almacenamiento privado de la foto de Yape", () => {
  const writtenKeys: string[] = [];

  beforeEach(() => {
    vi.stubEnv("AWS_ACCESS_KEY_ID", "");
    vi.stubEnv("AWS_SECRET_ACCESS_KEY", "");
    vi.stubEnv("S3_ACCESS_KEY_ID", "");
    vi.stubEnv("S3_SECRET_ACCESS_KEY", "");
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    for (const key of writtenKeys.splice(0)) {
      fs.rmSync(path.join(process.cwd(), "storage", "private", "comprobantes", key), {
        force: true,
      });
    }
  });

  it("guarda la foto fuera de public/ y la devuelve con su tipo de contenido", async () => {
    const result = await uploadPaymentProofToS3({
      orderId: 1,
      serie: "B001",
      number: 77,
      imageBase64: toDataUrl("image/png", PNG_BYTES),
    });
    writtenKeys.push(result.s3Key);

    expect(result.status).toBe("guardado");
    expect(result.publicUrl.startsWith("private://")).toBe(true);
    expect(
      fs.existsSync(path.join(process.cwd(), "public", "storage", "comprobantes", result.s3Key)),
    ).toBe(false);

    const proof = await readPaymentProof(result.s3Key);
    expect(proof?.contentType).toBe("image/png");
    expect(proof?.body.equals(PNG_BYTES)).toBe(true);
  });

  it("devuelve error y no guarda nada si la imagen no es válida", async () => {
    const result = await uploadPaymentProofToS3({
      orderId: 1,
      serie: "B001",
      number: 78,
      imageBase64: "data:image/jpeg;base64,AAAA",
    });

    expect(result.status).toBe("error");
    expect(result.s3Key).toBe("");
  });

  it("no lee claves fuera del formato esperado (evita recorrer rutas)", async () => {
    expect(await readPaymentProof("../../.env")).toBeNull();
    expect(await readPaymentProof("yape-vouchers/../../../.env")).toBeNull();
    expect(await readPaymentProof("boletas/2026/01/01/B001-000001.pdf")).toBeNull();
    expect(await readPaymentProof("")).toBeNull();
  });

  it("devuelve null si la clave es válida pero el archivo no existe", async () => {
    expect(await readPaymentProof("yape-vouchers/2020/01/01/B001-000001-proof-1.jpg")).toBeNull();
  });
});
