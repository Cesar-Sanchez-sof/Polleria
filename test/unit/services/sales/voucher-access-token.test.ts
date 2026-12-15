import { afterEach, describe, expect, it, vi } from "vitest";
import {
  createVoucherAccessToken,
  readVoucherAccessToken,
} from "@/lib/services/sales/voucher-access-token";

describe("enlaces privados de comprobantes", () => {
  afterEach(() => vi.unstubAllEnvs());

  it("usa un token opaco ligado al usuario y rechaza ID numérico o token alterado", () => {
    vi.stubEnv("SESSION_SECRET", "test-secret-for-voucher-access-1234567890");
    const token = createVoucherAccessToken(145, 7);
    expect(token).not.toContain("145");
    expect(readVoucherAccessToken(token, 7)).toBe(145);
    expect(readVoucherAccessToken(token, 8)).toBeNull();
    expect(readVoucherAccessToken("145", 7)).toBeNull();
    const last = token.at(-1) === "A" ? "B" : "A";
    expect(readVoucherAccessToken(token.slice(0, -1) + last, 7)).toBeNull();
  });
});
