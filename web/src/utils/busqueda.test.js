import { filtrarProductos, normalizar } from "./busqueda";

const productos = [
  { id: 3, codigo: "P-0003", nombre: "Aceite" },
  { id: 1, codigo: "P-0001", nombre: "Arroz" },
  { id: 2, codigo: "P-0002", nombre: "Azúcar" },
  { id: 4, codigo: "P-0004", nombre: "Ñame" },
  { id: 5, codigo: "P-0005", nombre: "Nabo" },
];

const nombres = (consulta) => filtrarProductos(productos, consulta).map((p) => p.nombre);

test("normalizar quita espacios, mayúsculas y tildes, pero conserva la ñ", () => {
  expect(normalizar("  AZÚCAR  ")).toBe("azucar");
  expect(normalizar("Pingüino")).toBe("pinguino");
  expect(normalizar("Ñame")).toBe("ñame");
});

test.each(["", "a", "az", "  az  "])(
  "no sugiere nada con menos de 3 caracteres: «%s» (RN-2, CA-1)",
  (consulta) => {
    expect(nombres(consulta)).toEqual([]);
  },
);

test("sugiere desde el 3.er carácter (CA-2)", () => {
  expect(nombres("azu")).toEqual(["Azúcar"]);
});

test("busca en cualquier parte del nombre sin mayúsculas ni tildes (RN-3, CA-3)", () => {
  expect(nombres("ZUC")).toEqual(["Azúcar"]);
  expect(nombres("azú")).toEqual(["Azúcar"]);
  expect(nombres("rro")).toEqual(["Arroz"]);
});

test("busca por código (CA-4)", () => {
  expect(nombres("p-0002")).toEqual(["Azúcar"]);
  expect(nombres("0002")).toEqual(["Azúcar"]);
  expect(nombres("P-000")).toHaveLength(5);
});

test("distingue la ñ de la n", () => {
  expect(nombres("ñam")).toEqual(["Ñame"]);
  expect(nombres("nab")).toEqual(["Nabo"]);
  expect(nombres("nam")).toEqual([]);
});

test("conserva el orden recibido de la API (RN-4, CA-6)", () => {
  expect(nombres("p-0")).toEqual(["Aceite", "Arroz", "Azúcar", "Ñame", "Nabo"]);
});

test("sin productos cargados no falla", () => {
  expect(filtrarProductos(undefined, "arroz")).toEqual([]);
});
