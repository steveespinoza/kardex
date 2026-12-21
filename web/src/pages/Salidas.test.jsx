import { screen, within } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { elegirProducto } from "../test/elegirProducto";
import { salidasDePrueba } from "../test/generar";
import { servidor } from "../test/servidor";
import { hoyIso } from "../utils/formato";
import Salidas from "./Salidas";

async function abrir({ productos = respuestas.productos.registros, manejadores = [] } = {}) {
  servidor.use(responder.productos(productos), responder.salidas(), ...manejadores);
  return renderizar(<Salidas />);
}

async function retirar(usuario, producto, cantidad) {
  await elegirProducto(usuario, screen.getByLabelText("Producto"), producto);
  await usuario.type(screen.getByLabelText("Cantidad a retirar"), cantidad);
  await usuario.click(screen.getByRole("button", { name: "Registrar salida" }));
}

test("muestra el stock disponible del producto elegido (CA-13; CA-11 de 003)", async () => {
  const { usuario } = await abrir();
  await elegirProducto(usuario, screen.getByLabelText("Producto"), "Arroz");
  expect(screen.getByLabelText("Stock disponible")).toHaveValue("15 kg");
});

test("registra la salida y muestra su costo", async () => {
  const capturado = {};
  const { usuario } = await abrir({
    manejadores: [responder.post("/api/salidas", respuestas.salida_creada, 201, capturado)],
  });
  await retirar(usuario, "Arroz", "5");

  expect(await screen.findByRole("status")).toHaveTextContent(
    "Salida S-0001 registrada: 5 kg por S/ 27.50.",
  );
  expect(capturado.cuerpo).toEqual({ producto_id: 1, fecha_salida: hoyIso(), cantidad: 5 });
});

test("muestra el rechazo por stock de la API sin borrar el formulario (CA-7)", async () => {
  // El stock en pantalla está desactualizado (20); la API sabe que solo quedan 15.
  const desactualizado = respuestas.productos.registros.map((p) =>
    p.nombre === "Arroz" ? { ...p, stock: 20 } : p,
  );
  const { usuario } = await abrir({
    productos: desactualizado,
    manejadores: [responder.post("/api/salidas", respuestas.error_stock_insuficiente, 409)],
  });
  await retirar(usuario, "Arroz", "16");

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "La cantidad solicitada (16) supera el stock disponible (15).",
  );
  expect(screen.getByLabelText("Cantidad a retirar")).toHaveValue(16);
  expect(screen.getByLabelText("Producto")).toHaveValue("Arroz");
  // El stock mostrado pasa a ser el que informa la API.
  expect(screen.getByLabelText("Stock disponible")).toHaveValue("15 kg");
});

test("avisa sin enviar cuando la cantidad supera el stock mostrado (CA-9)", async () => {
  const { usuario } = await abrir();
  await retirar(usuario, "Azúcar", "1");
  expect(screen.getByLabelText("Cantidad a retirar")).toHaveAccessibleDescription(
    "Supera el stock disponible (0)",
  );
});

test("lista las salidas con su costo", async () => {
  await abrir();
  const fila = (await screen.findByRole("cell", { name: "S-0001" })).closest("tr");
  expect(within(fila).getByText("S/ 27.50")).toBeInTheDocument();
});

test("un producto escrito sin elegirlo no muestra stock ni se envía (CA-8 de 003)", async () => {
  const capturado = {};
  const { usuario } = await abrir({
    manejadores: [responder.post("/api/salidas", respuestas.salida_creada, 201, capturado)],
  });
  await usuario.type(screen.getByLabelText("Producto"), "arroz");
  await usuario.type(screen.getByLabelText("Cantidad a retirar"), "1");
  await usuario.click(screen.getByRole("button", { name: "Registrar salida" }));

  expect(screen.getByLabelText("Stock disponible")).toHaveValue("");
  expect(screen.getByLabelText("Producto")).toHaveAccessibleDescription("Selecciona un producto");
  expect(capturado.cuerpo).toBeUndefined();
});

// --- Paginación (spec 005) ---------------------------------------------------------------

const codigosEnTabla = () =>
  screen
    .getAllByRole("row")
    .slice(1)
    .map((f) => within(f).getAllByRole("cell")[0].textContent);

test("con 12 salidas las muestra todas sin paginación (CA-4)", async () => {
  servidor.use(responder.salidas(salidasDePrueba(12)));
  renderizar(<Salidas />);
  await screen.findByRole("cell", { name: "S-0012" });
  expect(codigosEnTabla()).toHaveLength(12);
  expect(screen.queryByRole("navigation", { name: "Paginación" })).not.toBeInTheDocument();
});

test("con 30 salidas la página 1 tiene las 20 más recientes (CA-5)", async () => {
  servidor.use(responder.salidas(salidasDePrueba(30)));
  renderizar(<Salidas />);
  await screen.findByRole("cell", { name: "S-0030" });
  expect(codigosEnTabla()[0]).toBe("S-0030");
  expect(codigosEnTabla().at(-1)).toBe("S-0011");
  expect(screen.getByRole("navigation", { name: "Paginación" })).toHaveTextContent(
    "Página 1 de 2 · 30 registros",
  );
});

test("al registrar una salida desde la página 2 vuelve a la página 1 (CA-6 · RN-6)", async () => {
  servidor.use(
    responder.productos(),
    responder.salidas(salidasDePrueba(30)),
    responder.post("/api/salidas", respuestas.salida_creada, 201),
  );
  const { usuario } = renderizar(<Salidas />);
  await usuario.click(await screen.findByRole("button", { name: "Siguiente" }));
  await screen.findByRole("cell", { name: "S-0010" });

  await retirar(usuario, "Arroz", "5");

  expect(await screen.findByRole("cell", { name: "S-0030" })).toBeInTheDocument();
  expect(screen.getByRole("navigation", { name: "Paginación" })).toHaveTextContent("Página 1 de 2");
});
