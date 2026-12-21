import { fireEvent, screen } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { elegirProducto } from "../test/elegirProducto";
import { servidor } from "../test/servidor";
import { hoyIso } from "../utils/formato";
import Entradas from "./Entradas";

const RUTA = "/api/entradas/factura";

async function abrir(...manejadores) {
  servidor.use(responder.productos(), ...manejadores);
  return renderizar(<Entradas />);
}

const campo = (nombre, linea) => screen.getByLabelText(`${nombre} (línea ${linea})`);

async function completarCabecera(usuario) {
  await usuario.type(screen.getByLabelText("Proveedor"), "Distribuidora Sur");
  await usuario.type(screen.getByLabelText("N.º de factura"), "F001-123");
}

async function completarLinea(usuario, linea, { producto = "Arroz", cantidad, costo }) {
  await elegirProducto(usuario, campo("Producto", linea), producto);
  if (cantidad) await usuario.type(campo("Cantidad", linea), cantidad);
  if (costo) await usuario.type(campo("Costo unitario", linea), costo);
}

const agregar = (usuario) =>
  usuario.click(screen.getByRole("button", { name: "Agregar producto" }));
const registrar = (usuario) =>
  usuario.click(screen.getByRole("button", { name: "Registrar factura" }));

test("muestra la cabecera y una línea, sin la tabla de entradas registradas (CA-1)", async () => {
  await abrir();

  expect(screen.getByLabelText("Proveedor")).toHaveValue("");
  expect(screen.getByLabelText("Fecha de compra")).toHaveValue(hoyIso());
  expect(campo("Producto", 1)).toBeInTheDocument();
  expect(screen.queryByLabelText("Producto (línea 2)")).not.toBeInTheDocument();
  expect(screen.queryByText("Entradas registradas")).not.toBeInTheDocument();
});

test("agrega y quita líneas, siempre queda al menos una (CA-2)", async () => {
  const { usuario } = await abrir();
  expect(screen.getByRole("button", { name: "Quitar línea 1" })).toBeDisabled();

  await agregar(usuario);
  expect(campo("Producto", 2)).toHaveFocus();
  await usuario.click(screen.getByRole("button", { name: "Quitar línea 2" }));

  expect(screen.queryByLabelText("Producto (línea 2)")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Quitar línea 1" })).toBeDisabled();
});

test("muestra la unidad en solo lectura, los subtotales y el total (CA-3; CA-12 de 001)", async () => {
  const { usuario } = await abrir();
  await completarLinea(usuario, 1, { producto: "Arroz", cantidad: "10", costo: "5.50" });
  await agregar(usuario);
  await completarLinea(usuario, 2, { producto: "Azúcar", cantidad: "4", costo: "3.25" });

  expect(campo("Unidad", 1)).toHaveValue("kg");
  expect(campo("Unidad", 1)).toHaveAttribute("readonly");
  expect(campo("Subtotal", 1)).toHaveValue("S/ 55.00");
  expect(campo("Subtotal", 2)).toHaveValue("S/ 13.00");
  expect(screen.getByLabelText("Total de la factura")).toHaveValue("S/ 68.00");

  await usuario.clear(campo("Cantidad", 1));
  await usuario.type(campo("Cantidad", 1), "3");
  expect(screen.getByLabelText("Total de la factura")).toHaveValue("S/ 29.50");
});

test("registra la factura sin enviar unidad ni subtotales y reinicia el formulario (CA-4, CA-5)", async () => {
  const capturado = {};
  const { usuario } = await abrir(responder.post(RUTA, respuestas.factura_creada, 201, capturado));
  await completarCabecera(usuario);
  await completarLinea(usuario, 1, { producto: "Arroz", cantidad: "10", costo: "5.00" });
  await agregar(usuario);
  await completarLinea(usuario, 2, { producto: "Azúcar", cantidad: "4", costo: "3.25" });
  await registrar(usuario);

  expect(await screen.findByRole("status")).toHaveTextContent(
    "Entradas E-0001 a E-0002 registradas.",
  );
  expect(capturado.cuerpo).toEqual({
    proveedor: "Distribuidora Sur",
    nro_factura: "F001-123",
    fecha_compra: hoyIso(),
    lineas: [
      { producto_id: 1, cantidad: 10, costo_unitario: "5.00" },
      { producto_id: 2, cantidad: 4, costo_unitario: "3.25" },
    ],
  });
  expect(screen.getByLabelText("Proveedor")).toHaveValue("");
  expect(campo("Producto", 1)).toHaveValue("");
  expect(screen.queryByLabelText("Producto (línea 2)")).not.toBeInTheDocument();
});

test.each([
  ["Cantidad", "0", "Debe ser mayor que 0"],
  ["Cantidad", "2.5", "Debe ser un número entero"],
  ["Costo unitario", "0", "Debe ser mayor que 0"],
  ["Costo unitario", "1.234", "Máximo 2 decimales"],
])(
  "rechaza %s = %s en la línea 2 sin enviar nada (CA-6; CA-10 y CA-11 de 001)",
  async (nombre, valor, mensaje) => {
    const capturado = {};
    const { usuario } = await abrir(
      responder.post(RUTA, respuestas.factura_creada, 201, capturado),
    );
    await completarCabecera(usuario);
    await completarLinea(usuario, 1, { cantidad: "10", costo: "5.00" });
    await agregar(usuario);
    const datos = { producto: "Azúcar", cantidad: "4", costo: "3.25" };
    datos[nombre === "Cantidad" ? "cantidad" : "costo"] = valor;
    await completarLinea(usuario, 2, datos);
    await registrar(usuario);

    expect(campo(nombre, 2)).toHaveAccessibleDescription(mensaje);
    expect(capturado.cuerpo).toBeUndefined();
  },
);

test("rechaza un producto repetido en la factura sin enviar (CA-7)", async () => {
  const capturado = {};
  const { usuario } = await abrir(responder.post(RUTA, respuestas.factura_creada, 201, capturado));
  await completarCabecera(usuario);
  await completarLinea(usuario, 1, { cantidad: "1", costo: "1.00" });
  await agregar(usuario);
  await completarLinea(usuario, 2, { cantidad: "2", costo: "1.00" });
  await registrar(usuario);

  expect(campo("Producto", 2)).toHaveAccessibleDescription("Producto repetido en la factura");
  expect(capturado.cuerpo).toBeUndefined();
});

test("rechaza una cabecera incompleta o con fecha futura (CA-8; CA-18 de 001)", async () => {
  const { usuario } = await abrir();
  await completarLinea(usuario, 1, { cantidad: "1", costo: "1.00" });
  const manana = new Date();
  manana.setDate(manana.getDate() + 1);
  const fecha = screen.getByLabelText("Fecha de compra");
  expect(fecha).toHaveAttribute("max", hoyIso());
  fireEvent.change(fecha, { target: { value: hoyIso(manana) } });
  await registrar(usuario);

  expect(screen.getByLabelText("Proveedor")).toHaveAccessibleDescription("No puede estar vacío");
  expect(fecha).toHaveAccessibleDescription("La fecha no puede ser posterior a hoy");
});

test("muestra junto a cada campo los errores que devuelve la API (CA-6, CA-8)", async () => {
  const { usuario } = await abrir(responder.post(RUTA, respuestas.error_validacion_factura, 400));
  await completarCabecera(usuario);
  await completarLinea(usuario, 1, { cantidad: "10", costo: "5.00" });
  await agregar(usuario);
  await completarLinea(usuario, 2, { producto: "Azúcar", cantidad: "4", costo: "3.25" });
  await registrar(usuario);

  expect(await screen.findByText("Máximo 2 decimales")).toBeInTheDocument();
  expect(screen.getByLabelText("Proveedor")).toHaveAccessibleDescription("No puede estar vacío");
  expect(campo("Cantidad", 2)).toHaveAccessibleDescription("Debe ser mayor que 0");
});

test("muestra el producto repetido que informa la API (CA-7)", async () => {
  const { usuario } = await abrir(responder.post(RUTA, respuestas.error_producto_repetido, 400));
  await completarCabecera(usuario);
  await completarLinea(usuario, 1, { cantidad: "1", costo: "1.00" });
  await agregar(usuario);
  await completarLinea(usuario, 2, { producto: "Azúcar", cantidad: "2", costo: "1.00" });
  await registrar(usuario);

  expect(await screen.findByText("Producto repetido en la factura")).toBeInTheDocument();
  expect(campo("Producto", 2)).toHaveAccessibleDescription("Producto repetido en la factura");
});

test("no permite más de 50 líneas (CA-10)", async () => {
  await abrir();
  const boton = screen.getByRole("button", { name: "Agregar producto" });
  for (let i = 1; i < 50; i += 1) fireEvent.click(boton);

  expect(await screen.findByLabelText("Producto (línea 50)")).toBeInTheDocument();
  expect(boton).toBeDisabled();
});

test("un producto escrito sin elegirlo de las sugerencias no cuenta (CA-8 de 003)", async () => {
  const capturado = {};
  const { usuario } = await abrir(responder.post(RUTA, respuestas.factura_creada, 201, capturado));
  await completarCabecera(usuario);
  await usuario.type(campo("Producto", 1), "arroz");
  await usuario.type(campo("Cantidad", 1), "1");
  await usuario.type(campo("Costo unitario", 1), "1.00");
  await registrar(usuario);

  expect(campo("Producto", 1)).toHaveAccessibleDescription("Selecciona un producto");
  expect(campo("Producto", 1)).toHaveFocus();
  expect(campo("Unidad", 1)).toHaveValue("");
  expect(capturado.cuerpo).toBeUndefined();
});
