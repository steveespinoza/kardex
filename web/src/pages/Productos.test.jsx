import { screen, within } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { servidor } from "../test/servidor";
import Productos from "./Productos";

function fila(nombre) {
  return screen.getByRole("cell", { name: nombre }).closest("tr");
}

test("lista los productos con stock, costo promedio y valor (CA-15)", async () => {
  servidor.use(responder.productos());
  renderizar(<Productos />);

  const arroz = await screen.findByRole("cell", { name: "Arroz" });
  const celdas = within(arroz.closest("tr"));
  expect(celdas.getByText("P-0001")).toBeInTheDocument();
  expect(celdas.getByText("15")).toBeInTheDocument();
  expect(celdas.getByText("S/ 5.50")).toBeInTheDocument();
  expect(celdas.getByText("S/ 82.50")).toBeInTheDocument();
  expect(
    within(fila("Azúcar")).getByText("S/ 0.00", { selector: "td:last-child *" }),
  ).toBeInTheDocument();
});

test("registra un producto y limpia el formulario (CA-1)", async () => {
  const capturado = {};
  servidor.use(
    responder.productos([]),
    responder.post("/api/productos", respuestas.producto_creado, 201, capturado),
  );
  const { usuario } = renderizar(<Productos />);

  await usuario.type(screen.getByLabelText("Nombre"), "Arroz");
  await usuario.type(screen.getByLabelText("Categoría"), "Abarrotes");
  await usuario.type(screen.getByLabelText("Unidad"), "kg");
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  expect(await screen.findByRole("status")).toHaveTextContent("Producto P-0001 registrado");
  expect(capturado.cuerpo).toEqual({ nombre: "Arroz", categoria: "Abarrotes", unidad: "kg" });
  expect(screen.getByLabelText("Nombre")).toHaveValue("");
});

test("no envía si falta un campo y lo indica junto al campo (CA-3)", async () => {
  servidor.use(responder.productos([]));
  const { usuario } = renderizar(<Productos />);

  await usuario.type(screen.getByLabelText("Categoría"), "Abarrotes");
  await usuario.type(screen.getByLabelText("Unidad"), "kg");
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  expect(screen.getByLabelText("Nombre")).toHaveAccessibleDescription("No puede estar vacío");
});

test("muestra el nombre repetido junto al campo sin borrar lo escrito (CA-17)", async () => {
  servidor.use(
    responder.productos(),
    responder.post("/api/productos", respuestas.error_nombre_duplicado, 409),
  );
  const { usuario } = renderizar(<Productos />);

  await usuario.type(screen.getByLabelText("Nombre"), " arroz ");
  await usuario.type(screen.getByLabelText("Categoría"), "Abarrotes");
  await usuario.type(screen.getByLabelText("Unidad"), "kg");
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  const nombre = screen.getByLabelText("Nombre");
  expect(await screen.findByText("Ya existe un producto con este nombre")).toBeInTheDocument();
  expect(nombre).toHaveAccessibleDescription("Ya existe un producto con este nombre");
  expect(nombre).toHaveValue(" arroz ");
});
