import { fireEvent, screen, within } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { servidor } from "../test/servidor";
import { hoyIso } from "../utils/formato";
import Entradas from "./Entradas";

async function abrir(...manejadores) {
  servidor.use(responder.productos(), responder.entradas(), ...manejadores);
  const vista = renderizar(<Entradas />);
  await screen.findByRole("option", { name: "Arroz" });
  return vista;
}

async function completar(usuario, { cantidad = "10", costo = "5.00" } = {}) {
  await usuario.selectOptions(screen.getByLabelText("Producto"), "Arroz");
  await usuario.type(screen.getByLabelText("Proveedor"), "Distribuidora Sur");
  await usuario.type(screen.getByLabelText("N.º de factura"), "F001-123");
  if (cantidad) await usuario.type(screen.getByLabelText("Cantidad"), cantidad);
  if (costo) await usuario.type(screen.getByLabelText("Costo unitario (S/, sin IGV)"), costo);
}

const registrar = (usuario) =>
  usuario.click(screen.getByRole("button", { name: "Registrar entrada" }));

test("muestra la unidad del producto en solo lectura y recalcula el subtotal (CA-12)", async () => {
  const { usuario } = await abrir();
  await completar(usuario, { cantidad: "10", costo: "5" });

  const unidad = screen.getByLabelText("Unidad");
  expect(unidad).toHaveValue("kg");
  expect(unidad).toHaveAttribute("readonly");
  expect(screen.getByLabelText("Subtotal")).toHaveValue("S/ 50.00");

  await usuario.clear(screen.getByLabelText("Cantidad"));
  await usuario.type(screen.getByLabelText("Cantidad"), "3");
  expect(screen.getByLabelText("Subtotal")).toHaveValue("S/ 15.00");
});

test("registra la entrada sin enviar unidad ni subtotal (CA-4)", async () => {
  const capturado = {};
  const { usuario } = await abrir(
    responder.post("/api/entradas", respuestas.entrada_creada, 201, capturado),
  );
  await completar(usuario);
  await registrar(usuario);

  expect(await screen.findByRole("status")).toHaveTextContent("Entrada E-0001 registrada");
  expect(capturado.cuerpo).toEqual({
    producto_id: 1,
    proveedor: "Distribuidora Sur",
    nro_factura: "F001-123",
    fecha_compra: hoyIso(),
    cantidad: 10,
    costo_unitario: "5.00",
  });
});

test.each(["0", "2.5"])("rechaza la cantidad %s sin enviar (CA-10)", async (cantidad) => {
  const { usuario } = await abrir();
  await completar(usuario, { cantidad });
  await registrar(usuario);
  expect(screen.getByLabelText("Cantidad")).toHaveAccessibleDescription(
    cantidad === "0" ? "Debe ser mayor que 0" : "Debe ser un número entero",
  );
});

test.each([
  ["1.234", "Máximo 2 decimales"],
  ["0", "Debe ser mayor que 0"],
])("rechaza el costo %s sin enviar (CA-11)", async (costo, mensaje) => {
  const { usuario } = await abrir();
  await completar(usuario, { costo });
  await registrar(usuario);
  expect(screen.getByLabelText("Costo unitario (S/, sin IGV)")).toHaveAccessibleDescription(
    mensaje,
  );
});

test("rechaza una fecha futura sin enviar (CA-18)", async () => {
  const { usuario } = await abrir();
  await completar(usuario);
  const manana = new Date();
  manana.setDate(manana.getDate() + 1);
  const fecha = screen.getByLabelText("Fecha de compra");
  expect(fecha).toHaveAttribute("max", hoyIso());
  fireEvent.change(fecha, { target: { value: hoyIso(manana) } });
  await registrar(usuario);
  expect(fecha).toHaveAccessibleDescription("La fecha no puede ser posterior a hoy");
});

test("muestra junto a cada campo los errores que devuelve la API", async () => {
  const { usuario } = await abrir(
    responder.post("/api/entradas", respuestas.error_validacion_entrada, 400),
  );
  await completar(usuario);
  await registrar(usuario);
  expect(await screen.findByText("Máximo 2 decimales")).toBeInTheDocument();
  expect(screen.getByLabelText("Cantidad")).toHaveAccessibleDescription("Debe ser mayor que 0");
});

test("lista las entradas con su subtotal", async () => {
  await abrir();
  const fila = (await screen.findByRole("cell", { name: "E-0002" })).closest("tr");
  expect(within(fila).getByText("S/ 60.00")).toBeInTheDocument();
  expect(within(fila).getByText("20/12/2026")).toBeInTheDocument();
});
