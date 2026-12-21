import { obtener } from "./client";
import { conParametros } from "./parametros";

export const obtenerKardex = (productoId, pagina = 1) =>
  obtener(conParametros(`/api/kardex/${productoId}`, { pagina }));
