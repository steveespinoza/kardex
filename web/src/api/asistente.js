import { enviar } from "./client";

/** Envía la conversación completa; la API responde la última pregunta (spec 006). */
export const preguntar = (mensajes) => enviar("/api/asistente", { mensajes });
