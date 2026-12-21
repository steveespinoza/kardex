import { enviar, obtener } from "./client";

export const listarEntradas = () => obtener("/api/entradas");
export const registrarEntrada = (datos) => enviar("/api/entradas", datos);
