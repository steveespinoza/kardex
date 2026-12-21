import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import Paginacion from "./Paginacion";

const sobre = (pagina, paginas, total) => ({ registros: [], pagina, paginas, total });

test("muestra la página y el total de registros (RN-4)", () => {
  render(<Paginacion datos={sobre(2, 3, 45)} onCambiar={() => {}} />);
  expect(screen.getByRole("navigation", { name: "Paginación" })).toHaveTextContent(
    "Página 2 de 3 · 45 registros",
  );
});

test("en la primera página «Anterior» está desactivado (CA-3)", () => {
  render(<Paginacion datos={sobre(1, 3, 45)} onCambiar={() => {}} />);
  expect(screen.getByRole("button", { name: "Anterior" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Siguiente" })).toBeEnabled();
});

test("en la última página «Siguiente» está desactivado (CA-2)", () => {
  render(<Paginacion datos={sobre(3, 3, 45)} onCambiar={() => {}} />);
  expect(screen.getByRole("button", { name: "Siguiente" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Anterior" })).toBeEnabled();
});

test("avisa la página pedida", async () => {
  const onCambiar = vi.fn();
  const usuario = userEvent.setup();
  render(<Paginacion datos={sobre(2, 3, 45)} onCambiar={onCambiar} />);
  await usuario.click(screen.getByRole("button", { name: "Siguiente" }));
  await usuario.click(screen.getByRole("button", { name: "Anterior" }));
  expect(onCambiar.mock.calls).toEqual([[3], [1]]);
});

test("no se muestra si todo cabe en una página (CA-4)", () => {
  const { container } = render(<Paginacion datos={sobre(1, 1, 12)} onCambiar={() => {}} />);
  expect(container).toBeEmptyDOMElement();
});
