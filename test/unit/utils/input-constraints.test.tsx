// @vitest-environment jsdom

import { cleanup, fireEvent, render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Input } from "@/components/ui/input";
import { isValidOptionalPhone } from "@/lib/utils/input-constraints";

afterEach(cleanup);
describe("Input compartido: documentos y teléfonos", () => {
  it.each([
    ["tel", "+51abc987++", "+51987"],
    ["text", "00a123.4", "001234"],
  ])("filtra cambios en %s", (type, raw, expected) => {
    const change = vi.fn();
    const view = render(
      <Input type={type} inputMode="numeric" onChange={(e) => change(e.target.value)} />,
    );
    fireEvent.change(view.getByRole("textbox"), { target: { value: raw } });
    expect(change).toHaveBeenCalledWith(expected);
  });
  it("conserva letras en nombres", () => {
    const change = vi.fn();
    const view = render(<Input onChange={(e) => change(e.target.value)} />);
    fireEvent.change(view.getByRole("textbox"), { target: { value: "Empresa 123 SAC" } });
    expect(change).toHaveBeenCalledWith("Empresa 123 SAC");
  });
  it.each(["abc", "+", "12+34", "++51999", 12345])("servidor rechaza teléfono %s", (value) =>
    expect(isValidOptionalPhone(value)).toBe(false),
  );
  it.each(["", "987654321", "+51987654321", undefined])("admite teléfono opcional %s", (value) =>
    expect(isValidOptionalPhone(value)).toBe(true),
  );
});
