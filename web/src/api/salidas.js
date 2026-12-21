import { enviar, obtener } from "./client";
import { conParametros } from "./parametros";

export const listarSalidas = (pagina = 1) => obtener(conParametros("/api/salidas", { pagina }));
export const registrarSalida = (datos) => enviar("/api/salidas", datos);
