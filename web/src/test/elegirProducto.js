import { screen } from "@testing-library/react";

/** Escribe las 3 primeras letras del nombre en el buscador y elige la sugerencia. */
export async function elegirProducto(usuario, campo, nombre) {
  await usuario.clear(campo);
  await usuario.type(campo, nombre.slice(0, 3));
  await usuario.click(await screen.findByRole("option", { name: new RegExp(`^${nombre}P-`) }));
}
