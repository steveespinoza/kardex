import { screen, within } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { elegirProducto } from "../test/elegirProducto";
import { movimientosDePrueba } from "../test/generar";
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
  expect(screen.getByText("Selecciona un producto para ver su kardex.")).toBeInTheDocument();
});

test("muestra entradas, salidas y saldos agrupados (CA-14; CA-12 de 003)", async () => {
  servidor.use(responder.productos(), responder.kardex());
  const { usuario } = renderizar(<Kardex />);
  await elegirProducto(usuario, screen.getByLabelText("Producto"), "Arroz");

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
    responder.kardex({ producto: respuestas.productos.registros[1], movimientos: [] }),
  );
  const { usuario } = renderizar(<Kardex />);
  await elegirProducto(usuario, screen.getByLabelText("Producto"), "Azúcar");
  expect(await screen.findByText("Este producto aún no tiene movimientos.")).toBeInTheDocument();
});

test("muestra el saldo actual del producto (RN-7)", async () => {
  servidor.use(responder.productos(), responder.kardex());
  const { usuario } = renderizar(<Kardex />);
  await elegirProducto(usuario, screen.getByLabelText("Producto"), "Arroz");
  expect(await screen.findByText(/Saldo actual:/)).toHaveTextContent(
    "Saldo actual: 15 kg · Costo promedio S/ 5.50 · Valor S/ 82.50",
  );
});

test("pagina los movimientos y conserva el saldo actual (CA-8, CA-9)", async () => {
  servidor.use(
    responder.productos(),
    responder.kardex({ ...respuestas.kardex, movimientos: movimientosDePrueba(25) }),
  );
  const { usuario } = renderizar(<Kardex />);
  await elegirProducto(usuario, screen.getByLabelText("Producto"), "Arroz");

  await screen.findByRole("cell", { name: "E-0001" });
  expect(screen.getByRole("cell", { name: "E-0020" })).toBeInTheDocument();
  expect(screen.queryByRole("cell", { name: "E-0021" })).not.toBeInTheDocument();
  expect(screen.getByRole("navigation", { name: "Paginación" })).toHaveTextContent(
    "Página 1 de 2 · 25 registros",
  );

  await usuario.click(screen.getByRole("button", { name: "Siguiente" }));
  expect(await screen.findByRole("cell", { name: "E-0025" })).toBeInTheDocument();
  expect(screen.queryByRole("cell", { name: "E-0001" })).not.toBeInTheDocument();
  expect(screen.getByText(/Saldo actual:/)).toHaveTextContent("Saldo actual: 15 kg");
});

test("al elegir otro producto vuelve a la página 1 (RN-5)", async () => {
  servidor.use(
    responder.productos(),
    responder.kardex({ ...respuestas.kardex, movimientos: movimientosDePrueba(25) }),
  );
  const { usuario } = renderizar(<Kardex />);
  const campo = screen.getByLabelText("Producto");
  await elegirProducto(usuario, campo, "Arroz");
  await usuario.click(await screen.findByRole("button", { name: "Siguiente" }));
  await screen.findByRole("cell", { name: "E-0025" });

  await elegirProducto(usuario, campo, "Azúcar");
  expect(await screen.findByRole("cell", { name: "E-0001" })).toBeInTheDocument();
  expect(screen.getByRole("navigation", { name: "Paginación" })).toHaveTextContent("Página 1");
});
