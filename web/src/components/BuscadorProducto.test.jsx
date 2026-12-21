import { screen, waitFor } from "@testing-library/react";
import { useState } from "react";

import { responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { servidor } from "../test/servidor";
import BuscadorProducto from "./BuscadorProducto";

// Registros en el orden alfabético en que los entrega la API.
const productos = [
  { id: 3, codigo: "P-0003", nombre: "Aceite", unidad: "litro", stock: 0 },
  { id: 1, codigo: "P-0001", nombre: "Arroz", unidad: "kg", stock: 15 },
  { id: 4, codigo: "P-0004", nombre: "Arveja", unidad: "kg", stock: 0 },
  { id: 2, codigo: "P-0002", nombre: "Azúcar", unidad: "kg", stock: 0 },
];

function Prueba() {
  const [valor, setValor] = useState("");
  const [producto, setProducto] = useState(null);
  return (
    <>
      <label htmlFor="producto">Producto</label>
      <BuscadorProducto
        id="producto"
        valor={valor}
        onCambiar={(id, elegido) => {
          setValor(id);
          setProducto(elegido);
        }}
      />
      <p data-testid="elegido">{valor}</p>
      <p data-testid="stock">{producto?.stock}</p>
    </>
  );
}

function abrir(lista = productos, peticiones = []) {
  servidor.use(responder.productos(lista, peticiones));
  const { usuario } = renderizar(<Prueba />);
  return { usuario, campo: screen.getByRole("combobox", { name: "Producto" }) };
}

const elegido = () => screen.getByTestId("elegido").textContent;
const esperarOpciones = async () =>
  (await screen.findAllByRole("option")).map((o) => o.textContent);

test("con menos de 3 caracteres pide escribir más y no consulta la API (CA-1 de 003)", async () => {
  const peticiones = [];
  const { usuario, campo } = abrir(productos, peticiones);
  await usuario.type(campo, "az");

  expect(screen.getByText("Escribe al menos 3 caracteres")).toBeInTheDocument();
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(campo).toHaveAttribute("aria-expanded", "false");
  await new Promise((r) => setTimeout(r, 300));
  expect(peticiones).toEqual([]);
});

test("desde el 3.er carácter muestra las coincidencias con código y unidad (CA-2 de 003)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "azu");

  expect(await esperarOpciones()).toEqual(["AzúcarP-0002 · kg"]);
  expect(campo).toHaveAttribute("aria-expanded", "true");
  expect(screen.queryByText("Escribe al menos 3 caracteres")).not.toBeInTheDocument();
});

test("espera a que se deje de escribir y busca en la API con lo escrito (RN-9)", async () => {
  const peticiones = [];
  const { usuario, campo } = abrir(productos, peticiones);
  await usuario.type(campo, "arroz");

  expect(await esperarOpciones()).toEqual(["ArrozP-0001 · kg"]);
  expect(peticiones).toEqual(["?pagina=1&q=arroz"]);
});

test("avisa mientras busca", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arr");
  expect(screen.getByText("Buscando…")).toBeInTheDocument();
  await esperarOpciones();
  expect(screen.queryByText("Buscando…")).not.toBeInTheDocument();
});

test("indica cuando nada coincide (CA-5 de 003)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "xyz");

  expect(await screen.findByText("Sin coincidencias")).toBeInTheDocument();
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(elegido()).toBe("");
});

test("muestra las coincidencias en el orden recibido, que es alfabético (CA-6 de 003)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "p-0");
  expect((await esperarOpciones()).map((o) => o.split("P-")[0])).toEqual([
    "Aceite",
    "Arroz",
    "Arveja",
    "Azúcar",
  ]);
});

test("con más de 20 coincidencias muestra 20 y pide afinar la búsqueda (CA-13 · RN-10)", async () => {
  const muchos = Array.from({ length: 25 }, (_, i) => ({
    id: i + 1,
    codigo: `P-${String(i + 1).padStart(4, "0")}`,
    nombre: `Galleta ${String(i + 1).padStart(2, "0")}`,
    unidad: "paquete",
  }));
  const { usuario, campo } = abrir(muchos);
  await usuario.type(campo, "galleta");

  expect(await esperarOpciones()).toHaveLength(20);
  expect(screen.getByText("Hay más coincidencias: escribe más para afinar")).toBeInTheDocument();
});

test("elige con flechas y Enter y entrega el producto completo (CA-7 de 003)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arr");
  await esperarOpciones();
  await usuario.keyboard("{ArrowDown}");

  const opcion = screen.getByRole("option", { name: /Arroz/ });
  expect(opcion).toHaveAttribute("aria-selected", "true");
  expect(campo).toHaveAttribute("aria-activedescendant", opcion.id);

  await usuario.keyboard("{Enter}");
  expect(elegido()).toBe("1");
  expect(screen.getByTestId("stock")).toHaveTextContent("15");
  expect(campo).toHaveValue("Arroz");
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
});

test("las flechas recorren la lista sin salirse de ella", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "p-0");
  await esperarOpciones();
  await usuario.keyboard("{ArrowDown}{ArrowDown}{ArrowUp}{ArrowUp}{ArrowUp}");
  expect(screen.getByRole("option", { name: /Aceite/ })).toHaveAttribute("aria-selected", "true");

  await usuario.keyboard("{ArrowDown>6/}{Enter}");
  expect(elegido()).toBe("2");
});

test("elige con un clic", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arv");
  await usuario.click(await screen.findByRole("option", { name: /Arveja/ }));

  expect(elegido()).toBe("4");
  expect(campo).toHaveValue("Arveja");
  expect(campo).toHaveFocus();
});

test("escribir sin elegir deja el campo sin producto (RN-6 de 003)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arroz");
  await usuario.tab();

  expect(elegido()).toBe("");
  expect(campo).toHaveValue("arroz");
});

test("cambiar el texto después de elegir anula la elección (CA-9 de 003)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arr");
  await usuario.click(await screen.findByRole("option", { name: /Arroz/ }));
  await usuario.type(campo, "{Backspace}");

  expect(elegido()).toBe("");
  expect(campo).toHaveValue("Arro");
  expect(await esperarOpciones()).toEqual(["ArrozP-0001 · kg"]);
});

test("Esc cierra las sugerencias sin cambiar la elección (CA-13 de 003)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arr");
  await esperarOpciones();
  await usuario.keyboard("{ArrowDown}{Enter}");
  await usuario.clear(campo);
  await usuario.type(campo, "azu");
  await esperarOpciones();
  await usuario.keyboard("{Escape}");

  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(elegido()).toBe("");
});

test("Enter con la lista abierta o mientras busca no envía el formulario", async () => {
  const enviar = vi.fn((e) => e.preventDefault());
  servidor.use(responder.productos(productos));
  const { usuario } = renderizar(
    <form onSubmit={enviar}>
      <label htmlFor="p">Producto</label>
      <BuscadorProducto id="p" valor="" onCambiar={() => {}} />
    </form>,
  );
  const campo = screen.getByRole("combobox");
  await usuario.type(campo, "arr{Enter}");
  await esperarOpciones();
  await usuario.keyboard("{Enter}");
  expect(enviar).not.toHaveBeenCalled();
});

test("si el formulario vacía el valor, el campo queda vacío", async () => {
  function ConReinicio() {
    const [valor, setValor] = useState("");
    return (
      <>
        <label htmlFor="p">Producto</label>
        <BuscadorProducto id="p" valor={valor} onCambiar={setValor} />
        <button type="button" onClick={() => setValor("")}>
          Reiniciar
        </button>
      </>
    );
  }
  servidor.use(responder.productos(productos));
  const { usuario } = renderizar(<ConReinicio />);
  const campo = screen.getByRole("combobox");
  await usuario.type(campo, "arr");
  await usuario.click(await screen.findByRole("option", { name: /Arroz/ }));
  expect(campo).toHaveValue("Arroz");

  await usuario.click(screen.getByRole("button", { name: "Reiniciar" }));
  await waitFor(() => expect(campo).toHaveValue(""));
});
