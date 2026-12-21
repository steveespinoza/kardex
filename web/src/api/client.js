/** Cliente HTTP de la API. Convierte el formato de error de la API en ErrorApi. */

// URL de la API en otro dominio (p. ej. Render). Vacía: mismo origen (/api por proxy).
const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

export class ErrorApi extends Error {
  constructor(status, { codigo = "ERROR", mensaje = "Ocurrió un error.", detalle = {} } = {}) {
    super(mensaje);
    this.status = status;
    this.codigo = codigo;
    this.detalle = detalle;
  }

  /** Errores por campo, por ejemplo { nombre: "Ya existe un producto con este nombre" }. */
  get campos() {
    return this.detalle?.campos ?? {};
  }
}

function url(ruta) {
  return new URL(`${BASE}${ruta}`, window.location.origin).toString();
}

async function solicitar(ruta, opciones = {}) {
  let respuesta;
  try {
    respuesta = await fetch(url(ruta), {
      ...opciones,
      headers: { "Content-Type": "application/json", ...opciones.headers },
    });
  } catch {
    throw new ErrorApi(0, {
      codigo: "SIN_CONEXION",
      mensaje: "No se pudo conectar con el servidor.",
    });
  }
  const cuerpo = await respuesta.json().catch(() => null);
  if (!respuesta.ok) throw new ErrorApi(respuesta.status, cuerpo?.error);
  return cuerpo;
}

export const obtener = (ruta) => solicitar(ruta);
export const enviar = (ruta, datos) =>
  solicitar(ruta, { method: "POST", body: JSON.stringify(datos) });
