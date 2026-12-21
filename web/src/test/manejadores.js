/**
 * Manejadores MSW con respuestas reales capturadas de la API (respuestas.json).
 * Las listas imitan al servidor: leen `pagina` (y `q` en productos) de la URL y responden
 * con el mismo sobre { registros, pagina, por_pagina, total, paginas } (spec 005).
 */
import { http, HttpResponse } from "msw";

import { normalizar } from "../utils/busqueda";
import respuestas from "./respuestas.json";

export { respuestas };

export const POR_PAGINA = 20;

/** Sobre de una página, calculado como en el servidor. */
export function sobre(registros, pagina = 1) {
  const inicio = (pagina - 1) * POR_PAGINA;
  return {
    registros: registros.slice(inicio, inicio + POR_PAGINA),
    pagina,
    por_pagina: POR_PAGINA,
    total: registros.length,
    paginas: Math.max(1, Math.ceil(registros.length / POR_PAGINA)),
  };
}

const paginaDe = (request) => Number(new URL(request.url).searchParams.get("pagina") ?? 1);

const coincide = (q) => (p) =>
  normalizar(p.nombre).includes(normalizar(q)) || normalizar(p.codigo).includes(normalizar(q));

export const responder = {
  /** Lista de productos (registros en orden alfabético); con ?q= filtra como la API. */
  productos: (registros = respuestas.productos.registros, peticiones = []) =>
    http.get("/api/productos", ({ request }) => {
      const q = new URL(request.url).searchParams.get("q");
      peticiones.push(new URL(request.url).search);
      const lista = q ? registros.filter(coincide(q)) : registros;
      return HttpResponse.json(sobre(lista, paginaDe(request)));
    }),
  unidades: (datos = respuestas.unidades) =>
    http.get("/api/unidades", () => HttpResponse.json(datos)),
  categorias: (datos = respuestas.categorias) =>
    http.get("/api/categorias", () => HttpResponse.json(datos)),
  salidas: (registros = respuestas.salidas.registros) =>
    http.get("/api/salidas", ({ request }) =>
      HttpResponse.json(sobre(registros, paginaDe(request))),
    ),
  /** Kardex: guarda en `capturados` los parámetros de cada petición (filtros de la spec 007). */
  kardex: ({ producto, movimientos, periodo = null } = respuestas.kardex, capturados = []) =>
    http.get("/api/kardex/:id", ({ request }) => {
      const params = new URL(request.url).searchParams;
      capturados.push(Object.fromEntries(params));
      return HttpResponse.json({
        producto,
        movimientos: sobre(movimientos.registros ?? movimientos, paginaDe(request)),
        // Como la API: el resumen solo llega si se filtró por alguna fecha (RN-11 de 007).
        periodo: params.has("desde") || params.has("hasta") ? periodo : null,
      });
    }),
  /**
   * Asistente: `responderCon(cuerpo)` devuelve [respuesta, status] (puede ser una promesa,
   * para dejar la pregunta pendiente). Cada cuerpo recibido se agrega a `capturados`.
   */
  asistente: (responderCon = () => [{ respuesta: "Listo." }], capturados = []) =>
    http.post("/api/asistente", async ({ request }) => {
      const cuerpo = await request.json();
      capturados.push(cuerpo);
      const [respuesta, status = 200] = await responderCon(cuerpo);
      return HttpResponse.json(respuesta, { status });
    }),
  /** Responde un POST y guarda el cuerpo recibido en `capturado.cuerpo`. */
  post: (ruta, cuerpoRespuesta, status = 201, capturado = {}) =>
    http.post(ruta, async ({ request }) => {
      capturado.cuerpo = await request.json();
      return HttpResponse.json(cuerpoRespuesta, { status });
    }),
};
