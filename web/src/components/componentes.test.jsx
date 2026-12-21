import { render, screen } from "@testing-library/react";

import Alert from "./Alert";
import DataTable from "./DataTable";
import FormField from "./FormField";
import Moneda from "./Moneda";

const columnas = [
  { clave: "nombre", titulo: "Nombre" },
  { clave: "valor", titulo: "Valor", numerica: true, render: (f) => <Moneda valor={f.valor} /> },
];

describe("DataTable", () => {
  test("muestra filas con números alineados a la derecha", () => {
    render(<DataTable columnas={columnas} filas={[{ id: 1, nombre: "Arroz", valor: "82.5" }]} />);
    const celda = screen.getByText("S/ 82.50");
    expect(celda.closest("td")).toHaveClass("numero");
    expect(screen.getByRole("columnheader", { name: "Valor" })).toHaveClass("numero");
  });

  test("las columnas de cifras sin alinear llevan la clase cifra", () => {
    render(
      <DataTable
        columnas={[{ clave: "fecha", titulo: "Fecha", cifra: true }]}
        filas={[{ id: 1, fecha: "20/12/2026" }]}
      />,
    );
    expect(screen.getByRole("cell", { name: "20/12/2026" })).toHaveClass("cifra");
  });

  test("estado de carga", () => {
    render(<DataTable columnas={columnas} cargando />);
    expect(screen.getByRole("status")).toHaveTextContent("Cargando");
  });

  test("estado de error", () => {
    render(<DataTable columnas={columnas} error={new Error("sin conexión")} />);
    expect(screen.getByRole("alert")).toHaveTextContent("sin conexión");
  });

  test("estado vacío con indicación", () => {
    render(
      <DataTable columnas={columnas} filas={[]} mensajeVacio="Registra tu primer producto." />,
    );
    expect(screen.getByText("Registra tu primer producto.")).toBeInTheDocument();
  });

  test("encabezados agrupados", () => {
    render(
      <DataTable
        columnas={columnas}
        grupos={[{ titulo: "Saldo", columnas: 2 }]}
        filas={[{ id: 1, nombre: "Arroz", valor: "1" }]}
      />,
    );
    expect(screen.getByRole("columnheader", { name: "Saldo" })).toHaveAttribute("colspan", "2");
  });
});

test("FormField asocia la etiqueta y el error al control", () => {
  render(
    <FormField id="nombre" etiqueta="Nombre" error="No puede estar vacío">
      <input />
    </FormField>,
  );
  const control = screen.getByLabelText("Nombre");
  expect(control).toHaveAttribute("aria-invalid", "true");
  expect(control).toHaveAccessibleDescription("No puede estar vacío");
});

test("Alert de error se anuncia como alerta", () => {
  render(<Alert tipo="error">Algo falló</Alert>);
  expect(screen.getByRole("alert")).toHaveTextContent("Algo falló");
});
