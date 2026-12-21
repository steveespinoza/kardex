import { enviar, obtener } from "./client";
import { conParametros } from "./parametros";

/** Página de productos en orden alfabético; con `q`, solo los que coinciden (spec 005). */
export const listarProductos = ({ pagina = 1, q } = {}) =>
  obtener(conParametros("/api/productos", { pagina, q }));
export const crearProducto = (datos) => enviar("/api/productos", datos);
