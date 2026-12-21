import { obtener } from "./client";

export const listarUnidades = () => obtener("/api/unidades");
export const listarCategorias = () => obtener("/api/categorias");
