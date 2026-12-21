import { MINIMO_CARACTERES, normalizar } from "./busqueda";

// El filtro por nombre o código lo hace ahora la API (spec 005); aquí queda la normalización
// con la que el buscador decide si ya hay 3 caracteres.

test("normalizar quita espacios, mayúsculas y tildes, pero conserva la ñ", () => {
  expect(normalizar("  AZÚCAR  ")).toBe("azucar");
  expect(normalizar("Pingüino")).toBe("pinguino");
  expect(normalizar("Ñame")).toBe("ñame");
});

test("se busca desde el 3.er carácter, sin contar espacios extremos (RN-2 de 003)", () => {
  expect(MINIMO_CARACTERES).toBe(3);
  expect(normalizar("  az  ")).toHaveLength(2);
});
