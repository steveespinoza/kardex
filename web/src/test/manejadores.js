/** Manejadores MSW con respuestas reales capturadas de la API (respuestas.json). */
import { http, HttpResponse } from "msw";

import respuestas from "./respuestas.json";

export { respuestas };

export const responder = {
  productos: (datos = respuestas.productos) =>
    http.get("/api/productos", () => HttpResponse.json(datos)),
  unidades: (datos = respuestas.unidades) =>
    http.get("/api/unidades", () => HttpResponse.json(datos)),
  categorias: (datos = respuestas.categorias) =>
    http.get("/api/categorias", () => HttpResponse.json(datos)),
  salidas: (datos = respuestas.salidas) => http.get("/api/salidas", () => HttpResponse.json(datos)),
  kardex: (datos = respuestas.kardex) =>
    http.get("/api/kardex/:id", () => HttpResponse.json(datos)),
  /** Responde un POST y guarda el cuerpo recibido en `capturado.cuerpo`. */
  post: (ruta, cuerpoRespuesta, status = 201, capturado = {}) =>
    http.post(ruta, async ({ request }) => {
      capturado.cuerpo = await request.json();
      return HttpResponse.json(cuerpoRespuesta, { status });
    }),
};
