/**
 * Datos del servidor con TanStack Query. Tras registrar, se invalidan las consultas
 * afectadas para que stock, saldos y listas se vuelvan a pedir a la API.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { listarEntradas, registrarEntrada } from "../api/entradas";
import { obtenerKardex } from "../api/kardex";
import { crearProducto, listarProductos } from "../api/productos";
import { listarSalidas, registrarSalida } from "../api/salidas";

export const claves = {
  productos: ["productos"],
  entradas: ["entradas"],
  salidas: ["salidas"],
  kardex: (productoId) => ["kardex", String(productoId)],
};

export const useProductos = () =>
  useQuery({ queryKey: claves.productos, queryFn: listarProductos });

export const useEntradas = () => useQuery({ queryKey: claves.entradas, queryFn: listarEntradas });

export const useSalidas = () => useQuery({ queryKey: claves.salidas, queryFn: listarSalidas });

export const useKardex = (productoId) =>
  useQuery({
    queryKey: claves.kardex(productoId),
    queryFn: () => obtenerKardex(productoId),
    enabled: Boolean(productoId),
  });

function useRegistro(mutationFn, afectadas) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () =>
      Promise.all(afectadas.map((queryKey) => cliente.invalidateQueries({ queryKey }))),
  });
}

export const useCrearProducto = () => useRegistro(crearProducto, [claves.productos]);

export const useRegistrarEntrada = () =>
  useRegistro(registrarEntrada, [claves.productos, claves.entradas, ["kardex"]]);

export function useRegistrarSalida() {
  const cliente = useQueryClient();
  const registro = useRegistro(registrarSalida, [claves.productos, claves.salidas, ["kardex"]]);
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
