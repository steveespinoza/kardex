import { screen, within } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { servidor } from "../test/servidor";
import Kardex from "./Kardex";

function celdas(codigo) {
  const fila = screen.getByRole("cell", { name: codigo }).closest("tr");
  return within(fila)
    .getAllByRole("cell")
    .map((c) => c.textContent);
}

test("pide elegir un producto antes de mostrar movimientos", async () => {
  servidor.use(responder.productos());
  renderizar(<Kardex />);
  await screen.findByRole("option", { name: "Arroz" });
  expect(screen.getByText("Selecciona un producto para ver su kardex.")).toBeInTheDocument();
});

test("muestra entradas, salidas y saldos agrupados (CA-14)", async () => {
  servidor.use(responder.productos(), responder.kardex());
  const { usuario } = renderizar(<Kardex />);
  await screen.findByRole("option", { name: "Arroz" });
  await usuario.selectOptions(screen.getByLabelText("Producto"), "Arroz");

  await screen.findByRole("cell", { name: "S-0001" });
  for (const grupo of ["Entrada", "Salida", "Saldo"]) {
    expect(screen.getByRole("columnheader", { name: grupo })).toHaveAttribute("colspan", "3");
  }
  // Fecha, código, detalle | entrada (cant, c.u., total) | salida (…) | saldo (…)
  expect(celdas("E-0001")).toEqual([
    "20/12/2026",
    "E-0001",
    "Entrada",
    "10",
    "S/ 5.00",
    "S/ 50.00",
    "",
    "",
    "",
    "10",
    "S/ 5.00",
    "S/ 50.00",
  ]);
  expect(celdas("E-0002")).toEqual([
    "20/12/2026",
    "E-0002",
    "Entrada",
    "10",
    "S/ 6.00",
    "S/ 60.00",
    "",
    "",
    "",
    "20",
    "S/ 5.50",
    "S/ 110.00",
  ]);
  expect(celdas("S-0001")).toEqual([
    "20/12/2026",
    "S-0001",
    "Salida",
    "",
    "",
    "",
    "5",
    "S/ 5.50",
    "S/ 27.50",
    "15",
    "S/ 5.50",
    "S/ 82.50",
  ]);
});

test("indica cuando el producto no tiene movimientos", async () => {
  servidor.use(
    responder.productos(),
    responder.kardex({ producto: respuestas.productos[1], movimientos: [] }),
  );
  const { usuario } = renderizar(<Kardex />);
  await screen.findByRole("option", { name: "Azúcar" });
  await usuario.selectOptions(screen.getByLabelText("Producto"), "Azúcar");
  expect(await screen.findByText("Este producto aún no tiene movimientos.")).toBeInTheDocument();
});
