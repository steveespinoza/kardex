/**
 * Datos del servidor con TanStack Query. Tras registrar, se invalidan las consultas
 * afectadas (por prefijo: todas sus páginas) para que stock, saldos y listas se vuelvan
 * a pedir a la API.
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { preguntar } from "../api/asistente";
import { listarCategorias, listarUnidades } from "../api/catalogos";
import { registrarFactura } from "../api/entradas";
import { obtenerKardex } from "../api/kardex";
import { crearProducto, listarProductos } from "../api/productos";
import { listarSalidas, registrarSalida } from "../api/salidas";
import { MINIMO_CARACTERES, normalizar } from "../utils/busqueda";

export const claves = {
  productos: ["productos"],
  salidas: ["salidas"],
  kardex: ["kardex"],
  unidades: ["unidades"],
  categorias: ["categorias"],
};

// Al cambiar de página se sigue viendo la anterior hasta que llega la nueva (sin parpadeo).
const paginada = { placeholderData: keepPreviousData };

export const useProductos = (pagina = 1) =>
  useQuery({
    queryKey: [...claves.productos, "lista", pagina],
    queryFn: () => listarProductos({ pagina }),
    ...paginada,
  });

/** Primera página de productos que coinciden con `q`, desde el 3.er carácter (spec 005, RN-9). */
export function useBuscarProductos(q) {
  const buscado = q.trim();
  return useQuery({
    queryKey: [...claves.productos, "busqueda", buscado],
    queryFn: () => listarProductos({ q: buscado }),
    enabled: normalizar(buscado).length >= MINIMO_CARACTERES,
  });
}

// Unidades y categorías solo cambian fuera del sistema: basta con pedirlas una vez por visita.
export const useUnidades = () =>
  useQuery({ queryKey: claves.unidades, queryFn: listarUnidades, staleTime: Infinity });

export const useCategorias = () =>
  useQuery({ queryKey: claves.categorias, queryFn: listarCategorias, staleTime: Infinity });

export const useSalidas = (pagina = 1) =>
  useQuery({
    queryKey: [...claves.salidas, pagina],
    queryFn: () => listarSalidas(pagina),
    ...paginada,
  });

/**
 * Kardex de un producto con filtros opcionales (spec 007). Con `habilitado` en falso no se
 * consulta (por ejemplo, con un rango de fechas invertido).
 */
export function useKardex(productoId, pagina = 1, filtros = {}, habilitado = true) {
  const { desde = "", hasta = "", tipo = "" } = filtros;
  const consulta = [String(productoId), desde, hasta, tipo];
  return useQuery({
    queryKey: [...claves.kardex, ...consulta, pagina],
    queryFn: () => obtenerKardex(productoId, pagina, { desde, hasta, tipo }),
    enabled: Boolean(productoId) && habilitado,
    // Solo se conserva la página anterior si es del mismo producto y los mismos filtros, para
    // no mostrar el resumen de otro periodo.
    placeholderData: (anterior, previa) =>
      previa?.queryKey.slice(1, 5).join("|") === consulta.join("|") ? anterior : undefined,
  });
}

function useRegistro(mutationFn, afectadas) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () =>
      Promise.all(afectadas.map((queryKey) => cliente.invalidateQueries({ queryKey }))),
  });
}

export const useCrearProducto = () => useRegistro(crearProducto, [claves.productos]);

export const useRegistrarFactura = () =>
  useRegistro(registrarFactura, [claves.productos, claves.kardex]);

export function useRegistrarSalida() {
  const cliente = useQueryClient();
  const registro = useRegistro(registrarSalida, [claves.productos, claves.salidas, claves.kardex]);
  return {
    ...registro,
    mutateAsync: (datos) =>
      registro.mutateAsync(datos).catch((error) => {
        // Si la API rechaza por stock, el stock mostrado estaba desactualizado: se vuelve a pedir.
        if (error.codigo === "STOCK_INSUFICIENTE") {
          cliente.invalidateQueries({ queryKey: claves.productos });
        }
        throw error;
      }),
  };
}

/** Pregunta al asistente. No invalida nada: el asistente solo consulta (spec 006, RN-7). */
export const usePreguntar = () => useMutation({ mutationFn: preguntar });
