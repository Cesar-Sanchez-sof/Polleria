import { describe, expect, it } from "vitest";
import {
  isAlphanumericText,
  sanitizeAlphanumericText,
  sanitizeOrderNote,
} from "@/lib/utils/text-input";

describe("sanitizeOrderNote", () => {
  it("quita símbolos del texto que escribe el mozo", () => {
    expect(sanitizeOrderNote("Mesa #3, sin ají!")).toBe("Mesa 3 sin aji".replace("aji", "ají"));
  });

  it("conserva el prefijo del sistema [Mesas unidas: …] y su separador", () => {
    expect(sanitizeOrderNote("[Mesas unidas: 2, 3] - con niños!")).toBe(
      "[Mesas unidas: 2, 3] - con niños",
    );
    expect(sanitizeOrderNote("[Mesas unidas: 2]")).toBe("[Mesas unidas: 2]");
  });

  it("no respeta corchetes que no son del sistema", () => {
    expect(sanitizeOrderNote("[hola] mundo")).toBe("hola mundo");
  });
});

describe("sanitizeAlphanumericText", () => {
  it("conserva letras, tildes, ñ, números y espacios", () => {
    expect(sanitizeAlphanumericText("Papas bien doradas 2 ñandú Ángel")).toBe(
      "Papas bien doradas 2 ñandú Ángel",
    );
  });

  it("elimina signos y símbolos (comas, guiones, barras, emojis, saltos de línea)", () => {
    expect(sanitizeAlphanumericText("sin ají, <b>bien</b> dorado - 1/2 😀\nok")).toBe(
      "sin ají bbienb dorado  12 ok",
    );
  });

  it("devuelve cadena vacía si solo hay símbolos", () => {
    expect(sanitizeAlphanumericText("!@#$%^&*()")).toBe("");
  });
});

describe("isAlphanumericText", () => {
  it.each(["Cliente se retiró del salón", "Pedido 2", ""])("acepta %j", (text) => {
    expect(isAlphanumericText(text)).toBe(true);
  });

  it.each(["error, duplicado", "mesa-5", "a/b", "hola\nmundo", "ok!"])("rechaza %j", (text) => {
    expect(isAlphanumericText(text)).toBe(false);
  });
});
