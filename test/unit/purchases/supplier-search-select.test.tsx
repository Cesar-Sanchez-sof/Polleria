// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it } from "vitest";
import {
  type SupplierItem,
  SupplierSearchSelect,
} from "@/components/purchases/add/SupplierSearchSelect";

const SUPPLIERS: SupplierItem[] = [
  { id: 1, ruc: "20123456789", businessName: "Avícola San Fernando", active: true },
  { id: 2, ruc: "20987654321", businessName: "Distribuidora Lima Norte", active: true },
  { id: 3, ruc: "20555555555", businessName: "Proveedor Inactivo", active: false },
];

function Harness({ initialId = "" as number | "" }) {
  const [supplierId, setSupplierId] = useState<number | "">(initialId);
  return (
    <>
      <SupplierSearchSelect
        selectedSupplierId={supplierId}
        onSelectSupplier={(s) => setSupplierId(s.id)}
        onClearSupplier={() => setSupplierId("")}
        initialSuppliersList={SUPPLIERS}
      />
      <output data-testid="selected">{String(supplierId)}</output>
    </>
  );
}

const input = () => screen.getByRole("combobox") as HTMLInputElement;

afterEach(cleanup);

describe("SupplierSearchSelect: combo box de proveedores registrados", () => {
  it("lista solo los proveedores activos al abrirlo", () => {
    render(<Harness />);

    fireEvent.focus(input());

    expect(screen.getByText("Avícola San Fernando")).toBeTruthy();
    expect(screen.getByText("Distribuidora Lima Norte")).toBeTruthy();
    expect(screen.queryByText("Proveedor Inactivo")).toBeNull();
  });

  it("filtra al escribir, sin importar tildes ni mayúsculas, y también por RUC", () => {
    render(<Harness />);
    fireEvent.focus(input());

    fireEvent.change(input(), { target: { value: "avicola" } });
    expect(screen.getByText("Avícola San Fernando")).toBeTruthy();
    expect(screen.queryByText("Distribuidora Lima Norte")).toBeNull();

    fireEvent.change(input(), { target: { value: "20987" } });
    expect(screen.getByText("Distribuidora Lima Norte")).toBeTruthy();
  });

  it("no permite escribir símbolos en la búsqueda", () => {
    render(<Harness />);
    fireEvent.focus(input());

    fireEvent.change(input(), { target: { value: "ave<>%&*" } });

    expect(input().value).toBe("ave");
  });

  it("no ofrece registrar un proveedor nuevo desde el combo", () => {
    render(<Harness />);
    fireEvent.focus(input());
    fireEvent.change(input(), { target: { value: "inexistente" } });

    expect(screen.queryByText(/Registrar nuevo proveedor/i)).toBeNull();
    expect(screen.getByText(/Ningún proveedor registrado coincide/i)).toBeTruthy();
  });

  it("selecciona un proveedor al hacer clic y muestra su razón social y RUC", () => {
    render(<Harness />);
    fireEvent.focus(input());

    fireEvent.mouseDown(screen.getByText("Distribuidora Lima Norte"));

    expect(screen.getByTestId("selected").textContent).toBe("2");
    expect(input().value).toBe("Distribuidora Lima Norte (20987654321)");
  });

  it("al tocar el campo con un proveedor elegido borra la selección y muestra la lista completa", () => {
    render(<Harness initialId={1} />);
    expect(input().value).toBe("Avícola San Fernando (20123456789)");

    fireEvent.focus(input());

    expect(screen.getByTestId("selected").textContent).toBe("");
    expect(input().value).toBe("");
    expect(screen.getByText("Distribuidora Lima Norte")).toBeTruthy();
  });

  it("si se abandona el campo sin elegir otro, restaura el proveedor anterior", () => {
    render(<Harness initialId={1} />);
    fireEvent.focus(input());
    expect(screen.getByTestId("selected").textContent).toBe("");

    fireEvent.mouseDown(document.body);

    expect(screen.getByTestId("selected").textContent).toBe("1");
    expect(input().value).toBe("Avícola San Fernando (20123456789)");
  });

  it("el botón de borrar deja el campo vacío para elegir de nuevo", () => {
    render(<Harness initialId={2} />);

    fireEvent.mouseDown(screen.getByLabelText("Borrar proveedor"));

    expect(screen.getByTestId("selected").textContent).toBe("");
    expect(input().value).toBe("");
  });

  it("Enter elige el primer resultado filtrado", () => {
    render(<Harness />);
    fireEvent.focus(input());
    fireEvent.change(input(), { target: { value: "lima" } });

    fireEvent.keyDown(input(), { key: "Enter" });

    expect(screen.getByTestId("selected").textContent).toBe("2");
  });
});
