/** Agrega a la ruta los parámetros con valor, por ejemplo "/api/salidas?pagina=2". */
export function conParametros(ruta, parametros) {
  const consulta = new URLSearchParams();
  for (const [clave, valor] of Object.entries(parametros)) {
    if (valor !== undefined && valor !== null && valor !== "") consulta.set(clave, valor);
  }
  const texto = consulta.toString();
  return texto ? `${ruta}?${texto}` : ruta;
}
