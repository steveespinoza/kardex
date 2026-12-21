/**
 * Formato de montos y fechas para mostrar.
 * Los montos llegan de la API como texto ("27.50") y se formatean como texto, sin pasar por
 * números de coma flotante.
 */

export function moneda(valor) {
  const texto = String(valor ?? "0");
  const negativo = texto.startsWith("-");
  const [enteros, decimales = ""] = texto.replace("-", "").split(".");
  const conMiles = enteros.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${negativo ? "-" : ""}S/ ${conMiles}.${decimales.padEnd(2, "0").slice(0, 2)}`;
}

export function fecha(iso) {
  if (!iso) return "";
  const [anio, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${anio}`;
}

/** Fecha de hoy en formato AAAA-MM-DD según la zona horaria del navegador. */
export function hoyIso(ahora = new Date()) {
  const desfase = ahora.getTimezoneOffset() * 60000;
  return new Date(ahora.getTime() - desfase).toISOString().slice(0, 10);
}

/**
 * Subtotal mostrado mientras se escribe (cantidad × costo), calculado en céntimos enteros.
 * Es solo una ayuda visual: el subtotal oficial lo calcula la API.
 */
export function subtotal(cantidad, costo) {
  if (!/^\d+$/.test(String(cantidad)) || !/^\d+(\.\d{1,2})?$/.test(String(costo))) return null;
  const [enteros, decimales = ""] = String(costo).split(".");
  const centimos = BigInt(enteros) * 100n + BigInt(decimales.padEnd(2, "0"));
  const total = centimos * BigInt(cantidad);
  const texto = total.toString().padStart(3, "0");
  return `${texto.slice(0, -2)}.${texto.slice(-2)}`;
}

/** Suma montos en texto ("50.00", "13.00") en céntimos enteros; ignora los vacíos (null). */
export function sumaMontos(montos) {
  const centimos = montos
    .filter((monto) => monto != null)
    .reduce((total, monto) => {
      const [enteros, decimales = ""] = monto.split(".");
      return total + BigInt(enteros) * 100n + BigInt(decimales.padEnd(2, "0"));
    }, 0n);
  const texto = centimos.toString().padStart(3, "0");
  return `${texto.slice(0, -2)}.${texto.slice(-2)}`;
}

/** «Este mes»: del día 1 del mes de `hoy` hasta `hoy`, en AAAA-MM-DD (spec 007, RN-4). */
export function esteMes(hoy = hoyIso()) {
  return { desde: `${hoy.slice(0, 7)}-01`, hasta: hoy };
}

/** «Mes anterior»: del primer al último día del mes anterior al de `hoy` (spec 007, RN-4). */
export function mesAnterior(hoy = hoyIso()) {
  const [anio, mes] = hoy.split("-").map(Number);
  const anioAnterior = mes === 1 ? anio - 1 : anio;
  const mesAnteriorNumero = mes === 1 ? 12 : mes - 1;
  // El día 0 del mes siguiente es el último día del mes buscado.
  const ultimoDia = new Date(Date.UTC(anioAnterior, mesAnteriorNumero, 0)).getUTCDate();
  const prefijo = `${anioAnterior}-${String(mesAnteriorNumero).padStart(2, "0")}`;
  return { desde: `${prefijo}-01`, hasta: `${prefijo}-${String(ultimoDia).padStart(2, "0")}` };
}
