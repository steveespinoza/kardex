/** Caracteres que hay que escribir para que el buscador muestre sugerencias. */
export const MINIMO_CARACTERES = 3;

const N_CON_TILDE = /n\u0303/g;
const MARCAS = /[\u0300-\u036f]/g;

/**
 * Texto comparable: sin espacios en los extremos, en minúsculas y sin acentos.
 * La ñ se conserva porque en español es una letra distinta de la n.
 */
export function normalizar(texto) {
  return texto
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(N_CON_TILDE, "ñ")
    .replace(MARCAS, "")
    .normalize("NFC");
}

/** Productos cuyo nombre o código contiene la consulta, en el orden recibido. */
export function filtrarProductos(productos, consulta) {
  const buscado = normalizar(consulta);
  if (!productos || buscado.length < MINIMO_CARACTERES) return [];
  return productos.filter(
    (p) => normalizar(p.nombre).includes(buscado) || normalizar(p.codigo).includes(buscado),
  );
}
