// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({ api: vi.fn() }));
vi.mock("@/app/hr/_lib/hr-client", () => ({ api: m.api }));

import { emptyPersonal, type PersonalData, PersonalFields } from "@/app/hr/employees/EmployeeForm";

function Harness({ initial }: { initial?: Partial<PersonalData> }) {
  const [value, setValue] = useState<PersonalData>({ ...emptyPersonal(), ...initial });
  return <PersonalFields value={value} onChange={(p) => setValue((v) => ({ ...v, ...p }))} />;
}

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const NAME_FIELDS = [
  "p-first_name",
  "p-middle_name",
  "p-paternal_last_name",
  "p-maternal_last_name",
];

describe("Datos personales: nombres que vienen de RENIEC", () => {
  it("los nombres y apellidos son de solo lectura", () => {
    const { container } = render(
      <Harness initial={{ first_name: "JOSE", paternal_last_name: "CASTILLO" }} />,
    );
    for (const id of NAME_FIELDS) {
      const input = container.querySelector<HTMLInputElement>(`#${id}`)!;
      expect(input.readOnly).toBe(true);
    }
    expect(container.querySelector<HTMLInputElement>("#p-first_name")!.value).toBe("JOSE");
  });

  it("al consultar RENIEC se completan los nombres y apellidos", async () => {
    m.api.mockResolvedValue({
      success: true,
      data: { names: "JOSE PEDRO", paternalLastName: "CASTILLO", maternalLastName: "TERRONES" },
    });
    const { container } = render(<Harness initial={{ dni: "27427864" }} />);
    fireEvent.click(screen.getByRole("button", { name: /consultar reniec/i }));
    await waitFor(() =>
      expect(container.querySelector<HTMLInputElement>("#p-first_name")!.value).toBe("JOSE"),
    );
    expect(container.querySelector<HTMLInputElement>("#p-middle_name")!.value).toBe("PEDRO");
    expect(container.querySelector<HTMLInputElement>("#p-paternal_last_name")!.value).toBe(
      "CASTILLO",
    );
    expect(container.querySelector<HTMLInputElement>("#p-maternal_last_name")!.value).toBe(
      "TERRONES",
    );
  });

  it("al cambiar el DNI se vacían los nombres para no mezclar datos de otro documento", () => {
    const { container } = render(
      <Harness
        initial={{
          dni: "27427864",
          first_name: "JOSE",
          middle_name: "PEDRO",
          paternal_last_name: "CASTILLO",
          maternal_last_name: "TERRONES",
        }}
      />,
    );
    fireEvent.change(container.querySelector<HTMLInputElement>("#p-dni")!, {
      target: { value: "27427865" },
    });
    for (const id of NAME_FIELDS) {
      expect(container.querySelector<HTMLInputElement>(`#${id}`)!.value).toBe("");
    }
  });
});
