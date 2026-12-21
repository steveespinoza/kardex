import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";

import BuscadorProducto from "./BuscadorProducto";

const productos = [
  { id: 3, codigo: "P-0003", nombre: "Aceite", unidad: "litro" },
  { id: 1, codigo: "P-0001", nombre: "Arroz", unidad: "kg" },
  { id: 4, codigo: "P-0004", nombre: "Arveja", unidad: "kg" },
  { id: 2, codigo: "P-0002", nombre: "Azúcar", unidad: "kg" },
];

function Prueba({ cargando = false }) {
  const [valor, setValor] = useState("");
  return (
    <>
      <label htmlFor="producto">Producto</label>
      <BuscadorProducto
        id="producto"
        productos={cargando ? undefined : productos}
        cargando={cargando}
        valor={valor}
        onCambiar={setValor}
      />
      <p data-testid="elegido">{valor}</p>
    </>
  );
}

function abrir(props) {
  const usuario = userEvent.setup();
  render(<Prueba {...props} />);
  return { usuario, campo: screen.getByRole("combobox", { name: "Producto" }) };
}

const elegido = () => screen.getByTestId("elegido").textContent;
const opciones = () => screen.queryAllByRole("option").map((o) => o.textContent);

test("con menos de 3 caracteres pide escribir más y no sugiere (CA-1)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "az");

  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(screen.getByText("Escribe al menos 3 caracteres")).toBeInTheDocument();
  expect(campo).toHaveAttribute("aria-expanded", "false");
});

test("desde el 3.er carácter muestra las coincidencias con código y unidad (CA-2)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "azu");

  expect(opciones()).toEqual(["AzúcarP-0002 · kg"]);
  expect(campo).toHaveAttribute("aria-expanded", "true");
  expect(screen.queryByText("Escribe al menos 3 caracteres")).not.toBeInTheDocument();
});

test("indica cuando nada coincide (CA-5)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "xyz");

  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(screen.getByText("Sin coincidencias")).toBeInTheDocument();
  expect(elegido()).toBe("");
});

test("muestra las coincidencias en el orden recibido, que es alfabético (CA-6)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "p-0");
  expect(opciones().map((o) => o.split("P-")[0])).toEqual(["Aceite", "Arroz", "Arveja", "Azúcar"]);
});

test("elige con flechas y Enter (CA-7)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arr");
  await usuario.keyboard("{ArrowDown}");

  const opcion = screen.getByRole("option", { name: /Arroz/ });
  expect(opcion).toHaveAttribute("aria-selected", "true");
  expect(campo).toHaveAttribute("aria-activedescendant", opcion.id);

  await usuario.keyboard("{Enter}");
  expect(elegido()).toBe("1");
  expect(campo).toHaveValue("Arroz");
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
});

test("las flechas recorren la lista sin salirse de ella", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "p-0");
  await usuario.keyboard("{ArrowDown}{ArrowDown}{ArrowUp}{ArrowUp}{ArrowUp}");
  expect(screen.getByRole("option", { name: /Aceite/ })).toHaveAttribute("aria-selected", "true");

  await usuario.keyboard("{ArrowDown>6/}{Enter}");
  expect(elegido()).toBe("2");
});

test("elige con un clic", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arv");
  await usuario.click(screen.getByRole("option", { name: /Arveja/ }));

  expect(elegido()).toBe("4");
  expect(campo).toHaveValue("Arveja");
  expect(campo).toHaveFocus();
});

test("escribir sin elegir deja el campo sin producto (RN-6)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arroz");
  await usuario.tab();

  expect(elegido()).toBe("");
  expect(campo).toHaveValue("arroz");
});

test("cambiar el texto después de elegir anula la elección (CA-9)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arr");
  await usuario.click(screen.getByRole("option", { name: /Arroz/ }));
  await usuario.type(campo, "{Backspace}");

  expect(elegido()).toBe("");
  expect(campo).toHaveValue("Arro");
  expect(opciones()).toEqual(["ArrozP-0001 · kg"]);
});

test("Esc cierra las sugerencias sin cambiar la elección (CA-13)", async () => {
  const { usuario, campo } = abrir();
  await usuario.type(campo, "arr");
  await usuario.keyboard("{ArrowDown}{Enter}");
  await usuario.clear(campo);
  await usuario.type(campo, "azu");
  await usuario.keyboard("{Escape}");

  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(elegido()).toBe("");
});

test("Enter con la lista abierta no envía el formulario", async () => {
  const enviar = vi.fn((e) => e.preventDefault());
  const usuario = userEvent.setup();
  render(
    <form onSubmit={enviar}>
      <label htmlFor="p">Producto</label>
      <BuscadorProducto id="p" productos={productos} valor="" onCambiar={() => {}} />
    </form>,
  );
  await usuario.type(screen.getByRole("combobox"), "arr{Enter}");
  expect(enviar).not.toHaveBeenCalled();
});

test("avisa mientras cargan los productos", async () => {
  const { usuario, campo } = abrir({ cargando: true });
  await usuario.type(campo, "arr");
  expect(screen.getByText("Cargando productos…")).toBeInTheDocument();
});
