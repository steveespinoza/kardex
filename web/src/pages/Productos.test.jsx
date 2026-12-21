import { screen, within } from "@testing-library/react";

import { respuestas, responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { productosDePrueba } from "../test/generar";
import { servidor } from "../test/servidor";
import Productos from "./Productos";

const listas = () => [responder.unidades(), responder.categorias()];

async function abrirFormulario(usuario) {
  await usuario.click(screen.getByRole("button", { name: "Nuevo producto" }));
  const dialogo = screen.getByRole("dialog", { name: "Nuevo producto" });
  await within(dialogo).findByRole("option", { name: "Abarrotes" });
  await within(dialogo).findByRole("option", { name: "kg" });
  return dialogo;
}

async function completar(usuario, { nombre, categoria = "Abarrotes", unidad = "kg" } = {}) {
  if (nombre) await usuario.type(screen.getByLabelText("Nombre"), nombre);
  if (categoria) await usuario.selectOptions(screen.getByLabelText("Categoría"), categoria);
  if (unidad) await usuario.selectOptions(screen.getByLabelText("Unidad"), unidad);
}

const opciones = (etiqueta) =>
  within(screen.getByLabelText(etiqueta))
    .getAllByRole("option")
    .map((o) => o.textContent);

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

test("el formulario está oculto hasta pulsar Nuevo producto (CA-22)", async () => {
  servidor.use(responder.productos([]), ...listas());
  const { usuario } = renderizar(<Productos />);

  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("Nombre")).not.toBeInTheDocument();
  const dialogo = await abrirFormulario(usuario);
  expect(within(dialogo).getByLabelText("Nombre")).toHaveFocus();
});

test("Cancelar cierra el modal sin registrar (CA-22)", async () => {
  servidor.use(responder.productos([]), ...listas());
  const { usuario } = renderizar(<Productos />);

  await abrirFormulario(usuario);
  await usuario.type(screen.getByLabelText("Nombre"), "Arroz");
  await usuario.click(screen.getByRole("button", { name: "Cancelar" }));

  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Nuevo producto" })).toHaveFocus();
});

test("registra un producto, cierra el modal y confirma (CA-1, CA-22; CA-4 de 004)", async () => {
  const capturado = {};
  servidor.use(
    responder.productos([]),
    ...listas(),
    responder.post("/api/productos", respuestas.producto_creado, 201, capturado),
  );
  const { usuario } = renderizar(<Productos />);

  await abrirFormulario(usuario);
  await completar(usuario, { nombre: "Arroz" });
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  expect(await screen.findByRole("status")).toHaveTextContent("Producto P-0001 registrado");
  expect(capturado.cuerpo).toEqual({
    nombre: "Arroz",
    categoria_id: respuestas.categorias[0].id,
    unidad: "kg",
  });
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  await abrirFormulario(usuario);
  expect(screen.getByLabelText("Nombre")).toHaveValue("");
});

test("no envía si falta un campo y lo indica junto al campo (CA-3)", async () => {
  servidor.use(responder.productos([]), ...listas());
  const { usuario } = renderizar(<Productos />);

  await abrirFormulario(usuario);
  await completar(usuario);
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  expect(screen.getByLabelText("Nombre")).toHaveAccessibleDescription("No puede estar vacío");
  expect(screen.getByRole("dialog")).toBeInTheDocument();
});

test("muestra el nombre repetido junto al campo sin borrar lo escrito (CA-17)", async () => {
  servidor.use(
    responder.productos(),
    ...listas(),
    responder.post("/api/productos", respuestas.error_nombre_duplicado, 409),
  );
  const { usuario } = renderizar(<Productos />);

  const dialogo = await abrirFormulario(usuario);
  await completar(usuario, { nombre: " arroz " });
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  const nombre = screen.getByLabelText("Nombre");
  expect(await screen.findByText("Ya existe un producto con este nombre")).toBeInTheDocument();
  expect(nombre).toHaveAccessibleDescription("Ya existe un producto con este nombre");
  expect(nombre).toHaveValue(" arroz ");
  expect(dialogo).toBeInTheDocument();
});

test("Unidad y Categoría son listas en su orden y sin opción elegida (CA-1, CA-2 de 004)", async () => {
  servidor.use(responder.productos([]), ...listas());
  const { usuario } = renderizar(<Productos />);
  await abrirFormulario(usuario);

  expect(opciones("Unidad")).toEqual(["Selecciona…", ...respuestas.unidades]);
  expect(opciones("Categoría")).toEqual([
    "Selecciona…",
    ...respuestas.categorias.map((c) => c.nombre),
  ]);
  expect(screen.getByLabelText("Unidad")).toHaveValue("");
  expect(screen.getByLabelText("Categoría")).toHaveValue("");
});

test("sin categoría ni unidad marca ambos campos y no envía (CA-3 de 004)", async () => {
  const capturado = {};
  servidor.use(
    responder.productos([]),
    ...listas(),
    responder.post("/api/productos", respuestas.producto_creado, 201, capturado),
  );
  const { usuario } = renderizar(<Productos />);
  await abrirFormulario(usuario);
  await completar(usuario, { nombre: "Arroz", categoria: null, unidad: null });
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  expect(screen.getByLabelText("Categoría")).toHaveAccessibleDescription(
    "Selecciona una categoría",
  );
  expect(screen.getByLabelText("Unidad")).toHaveAccessibleDescription("Selecciona una unidad");
  expect(capturado.cuerpo).toBeUndefined();
});

test("muestra junto al campo la categoría que la API no encuentra (CA-6 de 004)", async () => {
  servidor.use(
    responder.productos([]),
    ...listas(),
    responder.post("/api/productos", respuestas.error_categoria_no_encontrada, 400),
  );
  const { usuario } = renderizar(<Productos />);
  await abrirFormulario(usuario);
  await completar(usuario, { nombre: "Arroz" });
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  expect(await screen.findByText("Elige una categoría de la lista")).toBeInTheDocument();
  expect(screen.getByLabelText("Categoría")).toHaveAccessibleDescription(
    "Elige una categoría de la lista",
  );
});

// --- Paginación (spec 005) ---------------------------------------------------------------

const navegacion = () => screen.getByRole("navigation", { name: "Paginación" });
const nombresEnTabla = () =>
  screen
    .getAllByRole("row")
    .slice(1)
    .map((f) => within(f).getAllByRole("cell")[1].textContent);

test("muestra 20 productos por página y avanza hasta la última (CA-1, CA-2, CA-3)", async () => {
  servidor.use(responder.productos(productosDePrueba(45)));
  const { usuario } = renderizar(<Productos />);

  await screen.findByRole("cell", { name: "Producto 01" });
  expect(nombresEnTabla()).toHaveLength(20);
  expect(navegacion()).toHaveTextContent("Página 1 de 3 · 45 registros");
  expect(screen.getByRole("button", { name: "Anterior" })).toBeDisabled();

  await usuario.click(screen.getByRole("button", { name: "Siguiente" }));
  await usuario.click(await screen.findByRole("button", { name: "Siguiente" }));
  await screen.findByRole("cell", { name: "Producto 45" });
  expect(nombresEnTabla()).toEqual([41, 42, 43, 44, 45].map((n) => `Producto ${n}`));
  expect(navegacion()).toHaveTextContent("Página 3 de 3 · 45 registros");
  expect(screen.getByRole("button", { name: "Siguiente" })).toBeDisabled();
});

test("con pocos productos no muestra la paginación (RN-4)", async () => {
  servidor.use(responder.productos());
  renderizar(<Productos />);
  await screen.findByRole("cell", { name: "Arroz" });
  expect(screen.queryByRole("navigation", { name: "Paginación" })).not.toBeInTheDocument();
});

test("al crear un producto vuelve a la página 1 (CA-7 · RN-6)", async () => {
  servidor.use(
    responder.productos(productosDePrueba(45)),
    ...listas(),
    responder.post("/api/productos", respuestas.producto_creado, 201),
  );
  const { usuario } = renderizar(<Productos />);
  await usuario.click(await screen.findByRole("button", { name: "Siguiente" }));
  await screen.findByRole("cell", { name: "Producto 21" });

  await abrirFormulario(usuario);
  await completar(usuario, { nombre: "Arroz" });
  await usuario.click(screen.getByRole("button", { name: "Registrar producto" }));

  expect(await screen.findByRole("cell", { name: "Producto 01" })).toBeInTheDocument();
  expect(navegacion()).toHaveTextContent("Página 1 de 3");
});
