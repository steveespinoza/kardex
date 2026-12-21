/**
 * Navegación entre páginas de una lista (spec 005, RN-4).
 * Recibe el sobre de la API ({ pagina, paginas, total }) y avisa con `onCambiar(pagina)`.
 * Si todo cabe en una página, no muestra nada.
 */
export default function Paginacion({ datos, onCambiar }) {
  if (!datos || datos.paginas <= 1) return null;
  const { pagina, paginas, total } = datos;
  return (
    <nav className="paginacion" aria-label="Paginación">
      <button
        className="boton boton-secundario"
        type="button"
        disabled={pagina <= 1}
        onClick={() => onCambiar(pagina - 1)}
      >
        Anterior
      </button>
      <p className="paginacion-texto" aria-live="polite">
        Página {pagina} de {paginas} · {total} registros
      </p>
      <button
        className="boton boton-secundario"
        type="button"
        disabled={pagina >= paginas}
        onClick={() => onCambiar(pagina + 1)}
      >
        Siguiente
      </button>
    </nav>
  );
}
