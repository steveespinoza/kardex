import { cloneElement } from "react";

/**
 * Campo con etiqueta visible y mensaje de error asociado al control (aria-describedby).
 * El control hijo recibe id, aria-invalid y aria-describedby.
 * Con `etiquetaOculta` la etiqueta solo la leen los lectores de pantalla (celdas de una tabla
 * cuyo encabezado de columna ya la muestra).
 */
export default function FormField({ id, etiqueta, error, ayuda, etiquetaOculta, children }) {
  const idError = `${id}-error`;
  const idAyuda = `${id}-ayuda`;
  const describe = [error && idError, ayuda && idAyuda].filter(Boolean).join(" ") || undefined;
  return (
    <div className={`campo${error ? " campo-con-error" : ""}`}>
      <label htmlFor={id} className={etiquetaOculta ? "solo-lector" : undefined}>
        {etiqueta}
      </label>
      {cloneElement(children, {
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": describe,
      })}
      {ayuda && (
        <small id={idAyuda} className="campo-ayuda">
          {ayuda}
        </small>
      )}
      {error && (
        <small id={idError} className="campo-error" role="alert">
          {error}
        </small>
      )}
    </div>
  );
}
