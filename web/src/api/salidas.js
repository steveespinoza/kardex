import { enviar, obtener } from "./client";

export const listarSalidas = () => obtener("/api/salidas");
export const registrarSalida = (datos) => enviar("/api/salidas", datos);
