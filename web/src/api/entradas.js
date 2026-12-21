import { enviar } from "./client";

export const registrarFactura = (datos) => enviar("/api/entradas/factura", datos);
