import { esteMes, fecha, hoyIso, mesAnterior, moneda, subtotal, sumaMontos } from "./formato";

describe("moneda", () => {
  test.each([
    ["27.50", "S/ 27.50"],
    ["0.00", "S/ 0.00"],
    ["5", "S/ 5.00"],
    ["1234567.8", "S/ 1,234,567.80"],
    ["-3.5", "-S/ 3.50"],
  ])("%s → %s", (entrada, esperado) => {
    expect(moneda(entrada)).toBe(esperado);
  });
});

test("fecha en formato dd/mm/aaaa", () => {
  expect(fecha("2026-12-20")).toBe("20/12/2026");
  expect(fecha("")).toBe("");
});

test("hoyIso usa la fecha local", () => {
  expect(hoyIso(new Date(2026, 11, 20, 23, 30))).toBe("2026-12-20");
});

describe("subtotal", () => {
  test.each([
    [10, "5.00", "50.00"],
    ["3", "2.5", "7.50"],
    [3, "0.10", "0.30"],
    [1, "0.05", "0.05"],
    [100000, "99999.99", "9999999000.00"],
  ])("%s × %s = %s", (cantidad, costo, esperado) => {
    expect(subtotal(cantidad, costo)).toBe(esperado);
  });

  test.each([
    ["", "5"],
    ["2.5", "5"],
    [2, "1.234"],
    [2, "abc"],
  ])("datos incompletos o inválidos (%s, %s) → null", (cantidad, costo) => {
    expect(subtotal(cantidad, costo)).toBeNull();
  });
});

describe("sumaMontos", () => {
  test("suma en céntimos exactos e ignora los vacíos", () => {
    expect(sumaMontos(["55.00", "13.00"])).toBe("68.00");
    expect(sumaMontos(["0.10", "0.20", null])).toBe("0.30");
    expect(sumaMontos([])).toBe("0.00");
  });
});

test("esteMes va del día 1 a hoy (CA-6 de 007)", () => {
  expect(esteMes("2026-12-21")).toEqual({ desde: "2026-12-01", hasta: "2026-12-21" });
  expect(esteMes("2026-01-01")).toEqual({ desde: "2026-01-01", hasta: "2026-01-01" });
});

test.each([
  ["2026-12-21", "2026-11-01", "2026-11-30"],
  ["2026-01-15", "2025-12-01", "2025-12-31"],
  ["2026-03-31", "2026-02-01", "2026-02-28"],
  ["2028-03-01", "2028-02-01", "2028-02-29"],
  ["2026-08-10", "2026-07-01", "2026-07-31"],
])("mesAnterior de %s va de %s a %s (CA-6 de 007)", (hoy, desde, hasta) => {
  expect(mesAnterior(hoy)).toEqual({ desde, hasta });
});
