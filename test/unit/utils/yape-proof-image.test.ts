import { describe, expect, it } from "vitest";
import {
  MAX_YAPE_PROOF_BYTES,
  scaleToMaxDimension,
  validateYapeProofFile,
  YAPE_PROOF_MAX_DIMENSION,
  YAPE_PROOF_TOO_LARGE_MESSAGE,
} from "@/lib/utils/yape-proof-image";

describe("yape-proof-image", () => {
  describe("validateYapeProofFile", () => {
    it("acepta una imagen de 6 MB (antes se rechazaba por el límite de 5 MB)", () => {
      expect(validateYapeProofFile({ size: 6 * 1024 * 1024, type: "image/jpeg" })).toBeNull();
    });

    it("acepta una imagen justo en el límite de 10 MB", () => {
      expect(validateYapeProofFile({ size: MAX_YAPE_PROOF_BYTES, type: "image/png" })).toBeNull();
    });

    it("rechaza una imagen mayor a 10 MB con el mensaje de límite", () => {
      expect(validateYapeProofFile({ size: MAX_YAPE_PROOF_BYTES + 1, type: "image/jpeg" })).toBe(
        YAPE_PROOF_TOO_LARGE_MESSAGE,
      );
    });

    it("rechaza archivos que no son imágenes", () => {
      expect(validateYapeProofFile({ size: 1024, type: "application/pdf" })).toContain("no es una");
    });

    it("acepta archivos sin tipo MIME informado por el navegador", () => {
      expect(validateYapeProofFile({ size: 1024, type: "" })).toBeNull();
    });
  });

  describe("scaleToMaxDimension", () => {
    it("no amplía imágenes que ya son pequeñas", () => {
      expect(scaleToMaxDimension(800, 600)).toEqual({ width: 800, height: 600 });
    });

    it("reduce una foto horizontal de celular manteniendo la proporción", () => {
      expect(scaleToMaxDimension(4000, 3000)).toEqual({
        width: YAPE_PROOF_MAX_DIMENSION,
        height: 1200,
      });
    });

    it("reduce una captura vertical manteniendo la proporción", () => {
      expect(scaleToMaxDimension(1080, 2400)).toEqual({ width: 720, height: 1600 });
    });

    it("nunca devuelve dimensiones menores a 1 px", () => {
      const result = scaleToMaxDimension(100000, 1);
      expect(result.width).toBe(YAPE_PROOF_MAX_DIMENSION);
      expect(result.height).toBe(1);
    });
  });
});
