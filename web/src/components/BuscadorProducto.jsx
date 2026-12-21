import { useEffect, useState } from "react";

import { filtrarProductos, MINIMO_CARACTERES, normalizar } from "../utils/busqueda";

/**
 * Campo de búsqueda de productos (patrón combobox de WAI-ARIA).
 * Sugiere por nombre o código desde el 3.er carácter; solo cuenta lo que se elige de la lista.
 * `valor` es el id elegido como texto ("" si no hay) y `onCambiar` recibe el nuevo id.
 * Recibe de FormField `id`, `aria-invalid` y `aria-describedby`, que pasan al input.
 */
export default function BuscadorProducto({
  id,
  productos,
  cargando = false,
  valor,
  onCambiar,
  onBlur,
  ref,
  ...aria
}) {
  const [texto, setTexto] = useState("");
  const [editando, setEditando] = useState(false);
  const [abierto, setAbierto] = useState(false);
  const [activo, setActivo] = useState(-1);

  const idLista = `${id}-sugerencias`;
  const idOpcion = (p) => `${id}-opcion-${p.id}`;
  const elegido = productos?.find((p) => String(p.id) === String(valor));
  const sugerencias = editando ? filtrarProductos(productos, texto) : [];
  const listaVisible = abierto && sugerencias.length > 0;
  const opcionActiva = listaVisible ? sugerencias[activo] : undefined;

  useEffect(() => {
    if (opcionActiva)
      document.getElementById(idOpcion(opcionActiva))?.scrollIntoView?.({ block: "nearest" });
  });

  function aviso() {
    if (!editando || !abierto) return "";
    const largo = normalizar(texto).length;
    if (largo === 0) return "";
    if (cargando) return "Cargando productos…";
    if (largo < MINIMO_CARACTERES) return `Escribe al menos ${MINIMO_CARACTERES} caracteres`;
    return sugerencias.length === 0 ? "Sin coincidencias" : "";
  }

  function escribir(evento) {
    setTexto(evento.target.value);
    setEditando(true);
    setAbierto(true);
    setActivo(-1);
    if (valor) onCambiar("");
  }

  function elegir(producto) {
    onCambiar(String(producto.id));
    setTexto(producto.nombre);
    setEditando(false);
    setAbierto(false);
    setActivo(-1);
  }

  function teclear(evento) {
    const ultimo = sugerencias.length - 1;
    switch (evento.key) {
      case "ArrowDown":
        evento.preventDefault();
        setAbierto(true);
        setActivo((i) => Math.min(i + 1, ultimo));
        break;
      case "ArrowUp":
        evento.preventDefault();
        setActivo((i) => Math.max(i - 1, 0));
        break;
      case "Enter":
        if (!listaVisible) return;
        evento.preventDefault();
        if (opcionActiva) elegir(opcionActiva);
        break;
      case "Escape":
        if (!abierto) return;
        evento.preventDefault();
        setAbierto(false);
        setActivo(-1);
        break;
      default:
    }
  }

  function salir() {
    setAbierto(false);
    setActivo(-1);
    onBlur?.();
  }

  return (
    <div className="buscador">
      <input
        {...aria}
        ref={ref}
        id={id}
        type="text"
        role="combobox"
        autoComplete="off"
        aria-autocomplete="list"
        aria-expanded={listaVisible}
        aria-controls={idLista}
        aria-activedescendant={opcionActiva ? idOpcion(opcionActiva) : undefined}
        value={editando ? texto : (elegido?.nombre ?? "")}
        onChange={escribir}
        onKeyDown={teclear}
        onFocus={() => editando && setAbierto(true)}
        onBlur={salir}
      />
      <ul id={idLista} role="listbox" className="buscador-lista" hidden={!listaVisible}>
        {listaVisible &&
          sugerencias.map((p, i) => (
            <li
              key={p.id}
              id={idOpcion(p)}
              role="option"
              aria-selected={i === activo}
              className="buscador-opcion"
              onMouseDown={(e) => {
                e.preventDefault();
                elegir(p);
              }}
            >
              <span>{p.nombre}</span>
              <span className="buscador-detalle">
                {p.codigo} · {p.unidad}
              </span>
            </li>
          ))}
      </ul>
      <small className="buscador-aviso" aria-live="polite">
        {aviso()}
      </small>
    </div>
  );
}
