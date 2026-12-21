/**
 * Lleva los errores por campo que devuelve la API a los campos del formulario.
 * `camposDelFormulario` es una lista de nombres o una función que dice si un nombre
 * (por ejemplo "lineas.1.cantidad") corresponde a un campo visible.
 * Devuelve el mensaje general cuando el error no corresponde a ningún campo visible.
 */
export function aplicarErroresDelServidor(error, setError, camposDelFormulario) {
  const esCampo =
    typeof camposDelFormulario === "function"
      ? camposDelFormulario
      : (campo) => camposDelFormulario.includes(campo);
  const pendientes = Object.entries(error.campos ?? {}).filter(([campo, mensaje]) => {
    if (!esCampo(campo)) return true;
    setError(campo, { type: "servidor", message: mensaje });
    return false;
  });
  const asignoAlguno = Object.keys(error.campos ?? {}).length > pendientes.length;
  return asignoAlguno && pendientes.length === 0 ? null : error.message;
}
