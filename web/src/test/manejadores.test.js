import { respuestas, sobre } from "./manejadores";
import { normalizar } from "../utils/busqueda";

// Los manejadores imitan al servidor: deben responder igual que las respuestas reales capturadas.

test("el sobre de una página coincide con el de la API", () => {
  expect(sobre(respuestas.productos.registros)).toEqual(respuestas.productos);
  expect(sobre(respuestas.salidas.registros)).toEqual(respuestas.salidas);
});

test("la búsqueda coincide con la de la API", () => {
  const coincide = (p) => normalizar(p.nombre).includes("arr");
  expect(sobre(respuestas.productos.registros.filter(coincide))).toEqual(
    respuestas.productos_busqueda,
  );
});
