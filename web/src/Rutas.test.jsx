import { screen } from "@testing-library/react";

import Rutas from "./Rutas";
import { renderizar } from "./test/renderizar";

test("la raíz lleva a Productos y la navegación muestra las 5 secciones", () => {
  renderizar(<Rutas />);
  const nav = screen.getByRole("navigation", { name: "Secciones" });
  for (const nombre of ["Productos", "Entradas", "Salidas", "Kardex", "Asistente"]) {
    expect(screen.getByRole("link", { name: nombre })).toBeInTheDocument();
  }
  expect(nav.querySelector("a.active")).toHaveTextContent("Productos");
});

test("navega entre secciones", async () => {
  const { usuario } = renderizar(<Rutas />);
  await usuario.click(screen.getByRole("link", { name: "Kardex" }));
  expect(screen.getByRole("heading", { level: 2, name: "Kardex" })).toBeInTheDocument();
});

test("el menú lleva al Asistente (spec 006, RN-1)", async () => {
  const { usuario } = renderizar(<Rutas />);
  await usuario.click(screen.getByRole("link", { name: "Asistente" }));
  expect(screen.getByRole("heading", { level: 2, name: "Asistente" })).toBeInTheDocument();
});
