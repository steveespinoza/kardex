/**
 * Tabla con estados de carga, error y vacío.
 * columnas: [{ clave, titulo, numerica?, render?(fila) }]
 * grupos (opcional): [{ titulo, columnas }] para una fila de encabezado agrupado.
 */
export default function DataTable({
  titulo,
  columnas,
  filas,
  claveFila = "id",
  grupos,
  cargando,
  error,
  mensajeVacio = "No hay registros todavía.",
}) {
  if (cargando) {
    return (
      <p className="estado" role="status">
        Cargando…
      </p>
    );
  }
  if (error) {
    return (
      <p className="estado estado-error" role="alert">
        No se pudieron cargar los datos: {error.message}
      </p>
    );
  }
  if (!filas?.length) return <p className="estado">{mensajeVacio}</p>;

  return (
    <div className="tabla-contenedor">
      <table>
        {titulo && <caption>{titulo}</caption>}
        <thead>
          {grupos && (
            <tr>
              {grupos.map((g) => (
                <th key={g.titulo} colSpan={g.columnas} scope="colgroup" className="grupo">
                  {g.titulo}
                </th>
              ))}
            </tr>
          )}
          <tr>
            {columnas.map((c) => (
              <th key={c.clave} scope="col" className={c.numerica ? "numero" : undefined}>
                {c.titulo}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filas.map((fila) => (
            <tr key={fila[claveFila]}>
              {columnas.map((c) => (
                <td key={c.clave} className={c.numerica ? "numero" : undefined}>
                  {c.render ? c.render(fila) : fila[c.clave]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
