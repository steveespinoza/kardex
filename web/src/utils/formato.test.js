import { fecha, hoyIso, moneda, subtotal, sumaMontos } from "./formato";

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
