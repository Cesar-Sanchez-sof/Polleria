// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DatePicker, type DatePickerProps } from "@/components/shared/DatePicker";
import { MonthPicker } from "@/components/shared/MonthPicker";

afterEach(cleanup);

function ControlledDate(
  props: Partial<DatePickerProps> & { initial?: string; spy?: (iso: string) => void },
) {
  const { initial = "", spy, ...rest } = props;
  const [value, setValue] = useState(initial);
  return (
    <DatePicker
      aria-label="Fecha"
      value={value}
      onChange={(iso) => {
        spy?.(iso);
        setValue(iso);
      }}
      {...rest}
    />
  );
}

const field = () => screen.getByLabelText("Fecha") as HTMLInputElement;

describe("DatePicker: escritura directa DD/MM/AAAA", () => {
  it("pone las barras solas y entrega la fecha ISO al completar", () => {
    const spy = vi.fn();
    render(<ControlledDate spy={spy} />);
    fireEvent.change(field(), { target: { value: "10122026" } });
    expect(field().value).toBe("10/12/2026");
    expect(spy).toHaveBeenLastCalledWith("2026-12-10");
  });

  it("no entrega nada mientras la fecha está incompleta", () => {
    const spy = vi.fn();
    render(<ControlledDate spy={spy} />);
    fireEvent.change(field(), { target: { value: "1012" } });
    expect(field().value).toBe("10/12");
    expect(spy).not.toHaveBeenCalled();
  });

  it("marca y no acepta una fecha inexistente; al salir vuelve al valor anterior", () => {
    const spy = vi.fn();
    render(<ControlledDate initial="2026-01-15" spy={spy} />);
    fireEvent.change(field(), { target: { value: "31022026" } });
    expect(field().getAttribute("aria-invalid")).toBe("true");
    expect(spy).not.toHaveBeenCalled();
    fireEvent.blur(field());
    expect(field().value).toBe("15/01/2026");
  });

  it("rechaza fechas fuera del mínimo y del máximo", () => {
    const spy = vi.fn();
    render(<ControlledDate initial="2026-06-10" min="2026-06-01" max="2026-06-30" spy={spy} />);
    fireEvent.change(field(), { target: { value: "01052026" } });
    fireEvent.change(field(), { target: { value: "01072026" } });
    expect(spy).not.toHaveBeenCalled();
    fireEvent.blur(field());
    expect(field().value).toBe("10/06/2026");
    fireEvent.change(field(), { target: { value: "20062026" } });
    expect(spy).toHaveBeenLastCalledWith("2026-06-20");
  });

  it("vaciar el campo limpia la fecha", () => {
    const spy = vi.fn();
    render(<ControlledDate initial="2026-06-10" spy={spy} />);
    fireEvent.change(field(), { target: { value: "" } });
    expect(spy).toHaveBeenLastCalledWith("");
  });

  it("si quien lo usa ignora el vaciado, al salir se restaura la fecha", () => {
    render(<DatePicker aria-label="Fecha" value="2026-06-10" onChange={() => {}} />);
    fireEvent.change(field(), { target: { value: "" } });
    fireEvent.blur(field());
    expect(field().value).toBe("10/06/2026");
  });

  it("con `name` envía el valor ISO en un campo oculto para formularios", () => {
    const { container } = render(<DatePicker name="date" value="2026-06-10" onChange={() => {}} />);
    expect(
      container.querySelector<HTMLInputElement>('input[type="hidden"][name="date"]')!.value,
    ).toBe("2026-06-10");
  });
});

describe("DatePicker: calendario", () => {
  it("al abrir muestra las listas de mes y año y deja marcar el día", () => {
    const spy = vi.fn();
    render(<ControlledDate initial="2026-06-10" spy={spy} />);
    fireEvent.click(screen.getByLabelText("Abrir calendario"));
    const month = screen.getByLabelText("Mes") as HTMLSelectElement;
    const year = screen.getByLabelText("Año") as HTMLSelectElement;
    expect(month.value).toBe("5");
    expect(year.value).toBe("2026");
    fireEvent.change(year, { target: { value: "2025" } });
    fireEvent.change(month, { target: { value: "2" } });
    fireEvent.click(screen.getByRole("button", { name: /15.*marzo.*2025|March 15.*2025/i }));
    expect(spy).toHaveBeenLastCalledWith("2025-03-15");
    expect(field().value).toBe("15/03/2025");
  });
});

describe("MonthPicker", () => {
  it("muestra el mes elegido y deja cambiar año y mes", () => {
    const onChange = vi.fn();
    render(<MonthPicker aria-label="Mes de prueba" value="2026-06" onChange={onChange} />);
    expect(screen.getByLabelText("Mes de prueba").textContent).toContain("Junio 2026");
    fireEvent.click(screen.getByLabelText("Mes de prueba"));
    fireEvent.change(screen.getByLabelText("Año"), { target: { value: "2024" } });
    fireEvent.click(screen.getByRole("button", { name: "Mar" }));
    expect(onChange).toHaveBeenLastCalledWith("2024-03");
  });

  it("deshabilita los meses posteriores al máximo", () => {
    render(
      <MonthPicker aria-label="Mes de prueba" value="2026-06" max="2026-06" onChange={() => {}} />,
    );
    fireEvent.click(screen.getByLabelText("Mes de prueba"));
    expect((screen.getByRole("button", { name: "Jul" }) as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole("button", { name: "Jun" }) as HTMLButtonElement).disabled).toBe(false);
  });
});
