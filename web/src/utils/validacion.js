/**
 * Reglas de validación del formulario, iguales a las de la API (solo por comodidad:
 * la API vuelve a validar todo).
 */
import { z } from "zod";

import { hoyIso } from "./formato";

export const texto = (maximo) =>
  z.string().trim().min(1, "No puede estar vacío").max(maximo, `Máximo ${maximo} caracteres`);

/** Id elegido en una lista: texto no vacío que se envía como número. */
export const idElegido = (mensaje) =>
  z
    .string()
    .min(1, mensaje)
    .transform((valor) => Number(valor));

export const productoId = idElegido("Selecciona un producto");

export const cantidad = z
  .string()
  .trim()
  .min(1, "Campo obligatorio")
  .regex(/^-?\d+$/, "Debe ser un número entero")
  .transform((valor) => Number(valor))
  .refine((valor) => valor > 0, "Debe ser mayor que 0");

export const costoUnitario = z
  .string()
  .trim()
  .min(1, "Campo obligatorio")
  .regex(/^-?\d+(\.\d+)?$/, "Debe ser un número")
  .regex(/^-?\d+(\.\d{1,2})?$/, "Máximo 2 decimales")
  .refine((valor) => /[1-9]/.test(valor) && !valor.startsWith("-"), "Debe ser mayor que 0");

export const fechaNoFutura = z
  .string()
  .regex(/^\d{4}-\d{2}-\d{2}$/, "Fecha inválida")
  .refine((valor) => valor <= hoyIso(), "La fecha no puede ser posterior a hoy");
