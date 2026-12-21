/** Registros de prueba en cantidad, con la forma de las respuestas reales de la API. */
import { respuestas } from "./manejadores";

const relleno = (n) => String(n).padStart(4, "0");

export const productosDePrueba = (cantidad) =>
  Array.from({ length: cantidad }, (_, i) => ({
    ...respuestas.productos.registros[0],
    id: i + 1,
    codigo: `P-${relleno(i + 1)}`,
    nombre: `Producto ${String(i + 1).padStart(2, "0")}`,
  }));

/** Salidas de la más reciente (S-n) a la más antigua (S-0001). */
export const salidasDePrueba = (cantidad) =>
  Array.from({ length: cantidad }, (_, i) => ({
    ...respuestas.salidas.registros[0],
    id: cantidad - i,
    codigo: `S-${relleno(cantidad - i)}`,
  }));

export const movimientosDePrueba = (cantidad) =>
  Array.from({ length: cantidad }, (_, i) => ({
    ...respuestas.kardex.movimientos.registros[0],
    codigo: `E-${relleno(i + 1)}`,
  }));
