/**
 * Preparación de la foto / captura del comprobante de Yape en el navegador.
 *
 * La imagen viaja como base64 dentro del JSON de `POST /api/sales`. Vercel rechaza
 * cuerpos de más de ~4,5 MB (413 sin JSON, que el cliente muestra como «No se pudo
 * registrar la venta»), y el base64 pesa ~33 % más que el archivo. Por eso se acepta
 * hasta 10 MB de archivo original, pero se redimensiona y recomprime a JPEG antes de
 * enviarla: una foto de celular queda en unos cientos de KB.
 */

/** Tamaño máximo del archivo original que puede elegir el usuario. */
export const MAX_YAPE_PROOF_BYTES = 10 * 1024 * 1024;

/** Lado mayor máximo tras redimensionar (suficiente para leer monto y operación). */
export const YAPE_PROOF_MAX_DIMENSION = 1600;

/** Calidad JPEG de la recompresión. */
export const YAPE_PROOF_JPEG_QUALITY = 0.8;

/**
 * Tamaño máximo del archivo que se envía tal cual si el navegador no puede
 * recomprimirlo (p. ej. formatos no soportados). Su base64 (~4 MB) queda bajo el
 * límite de 4,5 MB de la petición.
 */
export const MAX_YAPE_PROOF_RAW_FALLBACK_BYTES = 3 * 1024 * 1024;

export const YAPE_PROOF_TOO_LARGE_MESSAGE = "La imagen no debe superar los 10MB.";

interface FileLike {
  size: number;
  type: string;
}

/** Devuelve un mensaje de error si el archivo no es válido, o `null` si lo es. */
export function validateYapeProofFile(file: FileLike): string | null {
  if (file.type && !file.type.startsWith("image/")) {
    return "El archivo seleccionado no es una imagen.";
  }
  if (file.size > MAX_YAPE_PROOF_BYTES) {
    return YAPE_PROOF_TOO_LARGE_MESSAGE;
  }
  return null;
}

/** Calcula el tamaño final manteniendo la proporción y sin ampliar la imagen. */
export function scaleToMaxDimension(
  width: number,
  height: number,
  maxDimension: number = YAPE_PROOF_MAX_DIMENSION,
): { width: number; height: number } {
  const longest = Math.max(width, height);
  if (longest <= maxDimension) return { width, height };
  const ratio = maxDimension / longest;
  return {
    width: Math.max(1, Math.round(width * ratio)),
    height: Math.max(1, Math.round(height * ratio)),
  };
}

function readAsDataUrl(file: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result ?? ""));
    reader.onerror = () => reject(new Error("No se pudo leer la imagen seleccionada."));
    reader.readAsDataURL(file);
  });
}

async function compressToJpegDataUrl(file: File): Promise<string> {
  const bitmap = await createImageBitmap(file);
  try {
    const { width, height } = scaleToMaxDimension(bitmap.width, bitmap.height);
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Canvas no disponible");
    // Fondo blanco: los PNG con transparencia no deben quedar negros al pasar a JPEG.
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, width, height);
    context.drawImage(bitmap, 0, 0, width, height);
    return canvas.toDataURL("image/jpeg", YAPE_PROOF_JPEG_QUALITY);
  } finally {
    bitmap.close();
  }
}

/**
 * Valida y prepara la imagen del comprobante de Yape como data URL liviana.
 * Lanza un `Error` con un mensaje apto para mostrar al usuario.
 */
export async function readYapeProofImage(file: File): Promise<string> {
  const validationError = validateYapeProofFile(file);
  if (validationError) throw new Error(validationError);

  try {
    return await compressToJpegDataUrl(file);
  } catch {
    // El navegador no pudo decodificarla (p. ej. HEIC): solo se envía tal cual si es pequeña.
    if (file.size > MAX_YAPE_PROOF_RAW_FALLBACK_BYTES) {
      throw new Error(
        "No se pudo procesar la imagen. Toma la foto de nuevo o usa un formato JPG/PNG.",
      );
    }
    return readAsDataUrl(file);
  }
}
