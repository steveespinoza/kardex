/**
 * Lleva los errores por campo que devuelve la API a los campos del formulario.
 * Devuelve el mensaje general cuando el error no corresponde a ningún campo visible.
 */
export function aplicarErroresDelServidor(error, setError, camposDelFormulario) {
  const pendientes = Object.entries(error.campos ?? {}).filter(([campo, mensaje]) => {
    if (!camposDelFormulario.includes(campo)) return true;
    setError(campo, { type: "servidor", message: mensaje });
    return false;
  });
  const asignoAlguno = Object.keys(error.campos ?? {}).length > pendientes.length;
  return asignoAlguno && pendientes.length === 0 ? null : error.message;
}
