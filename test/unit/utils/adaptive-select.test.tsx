// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { AdaptiveSelect } from "@/components/ui/searchable-select";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

afterEach(cleanup);
const cities = ["Lima", "Cusco", "Piura", "Tacna", "Ica", "Arequipa"];
const options = () => cities.map((city) => <option key={city}>{city}</option>);

describe("selectores adaptativos", () => {
  it("cinco opciones también usan el Typeahead único", () => {
    const { container } = render(
      <AdaptiveSelect>
        {cities.slice(0, 5).map((city) => (
          <option key={city}>{city}</option>
        ))}
      </AdaptiveSelect>,
    );
    expect(container.querySelector("select")?.getAttribute("aria-hidden")).toBe("true");
    expect(screen.getByRole("combobox").tagName).toBe("INPUT");
  });
  it("seis opciones usan el Typeahead de la guía y conservan FormData", async () => {
    const changed = vi.fn();
    const { container } = render(
      <form>
        <AdaptiveSelect name="city" aria-label="Ciudad" onChange={changed}>
          {options()}
        </AdaptiveSelect>
      </form>,
    );
    fireEvent.click(screen.getByRole("button"));
    fireEvent.change(screen.getByRole("combobox", { name: "Ciudad" }), {
      target: { value: "areq" },
    });
    fireEvent.click(await screen.findByRole("option", { name: "Arequipa" }));
    expect(changed).toHaveBeenCalledOnce();
    expect(new FormData(container.querySelector("form")!).get("city")).toBe("Arequipa");
  });
  it("NativeSelect usa el mismo Typeahead con seis opciones", () => {
    const { container } = render(
      <NativeSelect>
        {cities.map((city) => (
          <NativeSelectOption key={city}>{city}</NativeSelectOption>
        ))}
      </NativeSelect>,
    );
    expect(screen.getByRole("combobox").tagName).toBe("INPUT");
    expect(container.querySelector("[data-slot=native-select-icon]")).toBeNull();
  });
  it("NativeSelect con opciones HTML muestra una sola flecha", () => {
    const { container } = render(<NativeSelect>{options()}</NativeSelect>);
    expect(screen.getByRole("combobox").tagName).toBe("INPUT");
    expect(container.querySelector("[data-slot=native-select-icon]")).toBeNull();
  });
  it("Select compuesto usa el mismo Typeahead", async () => {
    const change = vi.fn();
    render(
      <Select value="Lima" onValueChange={change}>
        <SelectTrigger>
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {cities.map((city) => (
            <SelectItem key={city} value={city}>
              {city}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>,
    );
    fireEvent.click(screen.getByRole("button"));
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "Tacna" } });
    fireEvent.click(await screen.findByRole("option", { name: "Tacna" }));
    expect(change.mock.calls[0][0]).toBe("Tacna");
  });
  it("una búsqueda sin coincidencias conserva la selección", async () => {
    const changed = vi.fn();
    render(
      <AdaptiveSelect value="Lima" onChange={changed}>
        {options()}
      </AdaptiveSelect>,
    );
    fireEvent.click(screen.getByRole("button"));
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "zzzz" } });
    expect(await screen.findByText("Sin resultados")).toBeTruthy();
    expect(changed).not.toHaveBeenCalled();
  });
  it("el campo deshabilitado no permite escribir", () => {
    render(<AdaptiveSelect disabled>{options()}</AdaptiveSelect>);
    expect((screen.getByRole("combobox") as HTMLInputElement).disabled).toBe(true);
  });
  it("conserva la selección al pasar de seis a cinco opciones", async () => {
    const view = render(<AdaptiveSelect>{options()}</AdaptiveSelect>);
    fireEvent.click(screen.getByRole("button"));
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "Cusco" } });
    fireEvent.click(await screen.findByRole("option", { name: "Cusco" }));
    view.rerender(
      <AdaptiveSelect>
        {cities.slice(0, 5).map((city) => (
          <option key={city}>{city}</option>
        ))}
      </AdaptiveSelect>,
    );
    expect((screen.getByRole("combobox") as HTMLInputElement).value).toBe("Cusco");
  });
  it("restaura el valor inicial al reiniciar el formulario", async () => {
    const { container } = render(
      <form>
        <AdaptiveSelect defaultValue="Piura" name="city">
          {options()}
        </AdaptiveSelect>
      </form>,
    );
    fireEvent.click(screen.getByRole("button"));
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "Cusco" } });
    fireEvent.click(await screen.findByRole("option", { name: "Cusco" }));
    fireEvent.reset(container.querySelector("form")!);
    await waitFor(() =>
      expect((screen.getByRole("combobox") as HTMLInputElement).value).toBe("Piura"),
    );
  });
});
