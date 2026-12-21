import { aplicarErroresDelServidor } from "./errores";

const error = (campos) => ({ message: "Hay datos inválidos en la solicitud.", campos });

test("asigna errores de campos con ruta de línea cuando se pasa una función", () => {
  const setError = vi.fn();
  const general = aplicarErroresDelServidor(
    error({ proveedor: "No puede estar vacío", "lineas.1.cantidad": "Debe ser mayor que 0" }),
    setError,
    (campo) => campo === "proveedor" || /^lineas\.\d+\.cantidad$/.test(campo),
  );

  expect(general).toBeNull();
  expect(setError).toHaveBeenCalledWith("lineas.1.cantidad", {
    type: "servidor",
    message: "Debe ser mayor que 0",
  });
});

test("devuelve el mensaje general si algún campo no es visible", () => {
  const setError = vi.fn();
  const general = aplicarErroresDelServidor(error({ otro: "x" }), setError, ["proveedor"]);

  expect(general).toBe("Hay datos inválidos en la solicitud.");
  expect(setError).not.toHaveBeenCalled();
});
