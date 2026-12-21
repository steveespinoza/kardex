import { fireEvent, screen, waitFor, within } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { elegirProducto } from "../test/elegirProducto";
import { movimientosDePrueba } from "../test/generar";
import { servidor } from "../test/servidor";
import { esteMes, mesAnterior } from "../utils/formato";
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

// --- Filtros del kardex (spec 007) ---------------------------------------------------------

const conPeriodo = { ...respuestas.kardex, periodo: respuestas.periodo_kardex };

function fijarFecha(etiqueta, valor) {
  fireEvent.change(screen.getByLabelText(etiqueta), { target: { value: valor } });
}

async function abrirArroz(manejador = responder.kardex(conPeriodo)) {
  servidor.use(responder.productos(), manejador);
  const resultado = renderizar(<Kardex />);
  await elegirProducto(resultado.usuario, screen.getByLabelText("Producto"), "Arroz");
  await screen.findByRole("cell", { name: "E-0001" });
  return resultado;
}

test("envía las fechas y el tipo elegidos (RN-1, RN-2)", async () => {
  const capturados = [];
  const { usuario } = await abrirArroz(responder.kardex(conPeriodo, capturados));

  fijarFecha("Desde", "2026-12-01");
  fijarFecha("Hasta", "2026-12-31");
  await usuario.selectOptions(screen.getByLabelText("Tipo"), "Salidas");

  await waitFor(() =>
    expect(capturados.at(-1)).toEqual({
      pagina: "1",
      desde: "2026-12-01",
      hasta: "2026-12-31",
      tipo: "salida",
    }),
  );
  expect(capturados[0]).toEqual({ pagina: "1" });
});

test("muestra el resumen del periodo (CA-2 · RN-6)", async () => {
  await abrirArroz();
  fijarFecha("Desde", "2026-12-01");

  const resumen = await screen.findByRole("region", { name: "Resumen del periodo" });
  expect(within(resumen).getByText("Saldo inicial").closest("div")).toHaveTextContent(
    "Saldo inicial15 kgC.P. S/ 3.50Valor S/ 52.50",
  );
  expect(within(resumen).getByText("Entradas").closest("div")).toHaveTextContent(
    "Entradas10 kgS/ 41.00",
  );
  expect(within(resumen).getByText("Salidas").closest("div")).toHaveTextContent(
    "Salidas6 kgS/ 22.44",
  );
  expect(within(resumen).getByText("Saldo final").closest("div")).toHaveTextContent(
    "Saldo final19 kgC.P. S/ 3.74Valor S/ 71.06",
  );
  expect(screen.queryByRole("note")).not.toBeInTheDocument();
});

test("sin fechas no muestra el resumen (RN-11)", async () => {
  await abrirArroz(responder.kardex());
  expect(screen.queryByRole("region", { name: "Resumen del periodo" })).not.toBeInTheDocument();
});

test("avisa si hay movimientos fuera de orden de fecha (CA-14 · RN-12)", async () => {
  const periodo = { ...respuestas.periodo_kardex, fuera_de_orden: true };
  await abrirArroz(responder.kardex({ ...respuestas.kardex, periodo }));
  fijarFecha("Desde", "2026-11-01");

  expect(await screen.findByRole("note")).toHaveTextContent(
    "Hay movimientos registrados fuera de orden de fecha en este periodo",
  );
});

test("un rango invertido no consulta y muestra el error (CA-5 · RN-3)", async () => {
  const capturados = [];
  await abrirArroz(responder.kardex(conPeriodo, capturados));
  const consultas = capturados.length;

  fijarFecha("Hasta", "2026-12-01");
  await waitFor(() => expect(capturados).toHaveLength(consultas + 1));
  fijarFecha("Desde", "2026-12-10");

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "La fecha Desde no puede ser posterior a Hasta",
  );
  expect(screen.getByLabelText("Desde")).toHaveAttribute("aria-invalid", "true");
  expect(capturados).toHaveLength(consultas + 1);
});

test("los atajos llenan las fechas y Limpiar las vacía (CA-6, CA-11 · RN-4)", async () => {
  const { usuario } = await abrirArroz();

  await usuario.click(screen.getByRole("button", { name: "Este mes" }));
  expect(screen.getByLabelText("Desde")).toHaveValue(esteMes().desde);
  expect(screen.getByLabelText("Hasta")).toHaveValue(esteMes().hasta);

  await usuario.click(screen.getByRole("button", { name: "Mes anterior" }));
  expect(screen.getByLabelText("Desde")).toHaveValue(mesAnterior().desde);
  expect(screen.getByLabelText("Hasta")).toHaveValue(mesAnterior().hasta);
  await usuario.selectOptions(screen.getByLabelText("Tipo"), "Entradas");
  expect(await screen.findByRole("region", { name: "Resumen del periodo" })).toBeInTheDocument();

  await usuario.click(screen.getByRole("button", { name: "Limpiar" }));
  expect(screen.getByLabelText("Desde")).toHaveValue("");
  expect(screen.getByLabelText("Hasta")).toHaveValue("");
  expect(screen.getByLabelText("Tipo")).toHaveValue("");
  await waitFor(() =>
    expect(screen.queryByRole("region", { name: "Resumen del periodo" })).not.toBeInTheDocument(),
  );
});

test("al cambiar un filtro vuelve a la página 1 (CA-9 · RN-8)", async () => {
  const capturados = [];
  const datos = { ...conPeriodo, movimientos: movimientosDePrueba(25) };
  const { usuario } = await abrirArroz(responder.kardex(datos, capturados));
  await usuario.click(screen.getByRole("button", { name: "Siguiente" }));
  await screen.findByRole("cell", { name: "E-0025" });

  fijarFecha("Desde", "2026-12-01");

  expect(await screen.findByRole("cell", { name: "E-0001" })).toBeInTheDocument();
  expect(capturados.at(-1)).toEqual({ pagina: "1", desde: "2026-12-01" });
});

test("al elegir otro producto conserva los filtros (CA-10 · RN-10)", async () => {
  const capturados = [];
  const { usuario } = await abrirArroz(responder.kardex(conPeriodo, capturados));
  fijarFecha("Desde", "2026-12-01");
  await usuario.selectOptions(screen.getByLabelText("Tipo"), "Entradas");

  await elegirProducto(usuario, screen.getByLabelText("Producto"), "Azúcar");

  expect(screen.getByLabelText("Desde")).toHaveValue("2026-12-01");
  await waitFor(() =>
    expect(capturados.at(-1)).toEqual({ pagina: "1", desde: "2026-12-01", tipo: "entrada" }),
  );
});

test("con filtros mantiene el saldo actual y avisa del periodo vacío (CA-4, CA-12)", async () => {
  servidor.use(responder.productos(), responder.kardex({ ...conPeriodo, movimientos: [] }));
  const { usuario } = renderizar(<Kardex />);
  await elegirProducto(usuario, screen.getByLabelText("Producto"), "Arroz");
  await screen.findByText("Este producto aún no tiene movimientos.");

  fijarFecha("Desde", "2026-11-26");

  expect(await screen.findByText("No hay movimientos en este periodo.")).toBeInTheDocument();
  expect(screen.getByText(/Saldo actual:/)).toHaveTextContent("Saldo actual: 15 kg");
});
