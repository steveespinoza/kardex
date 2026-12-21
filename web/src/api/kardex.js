import { obtener } from "./client";
import { conParametros } from "./parametros";

/** Kardex de un producto; `filtros` lleva `desde`, `hasta` y `tipo` (spec 007), todos opcionales. */
export const obtenerKardex = (productoId, pagina = 1, filtros = {}) =>
  obtener(conParametros(`/api/kardex/${productoId}`, { pagina, ...filtros }));
