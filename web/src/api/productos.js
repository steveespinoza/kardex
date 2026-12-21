import { enviar, obtener } from "./client";

export const listarProductos = () => obtener("/api/productos");
export const crearProducto = (datos) => enviar("/api/productos", datos);
