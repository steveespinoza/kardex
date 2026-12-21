import { obtener } from "./client";

export const obtenerKardex = (productoId) => obtener(`/api/kardex/${productoId}`);
