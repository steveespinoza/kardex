import { useEffect, useState } from "react";

import { useBuscarProductos } from "../hooks/consultas";
import { useRetardado } from "../hooks/useRetardado";
import { MINIMO_CARACTERES, normalizar } from "../utils/busqueda";

/**
 * Campo de búsqueda de productos (patrón combobox de WAI-ARIA).
 * Busca en la API por nombre o código desde el 3.er carácter, entre todos los productos
 * (spec 005, RN-9), y muestra como máximo 20 sugerencias (RN-10).
 * Solo cuenta lo que se elige de la lista.
 * `valor` es el id elegido como texto ("" si no hay). `onCambiar(id, producto)` recibe el
 * nuevo id y el producto completo (o "" y null al anular la elección).
 * Recibe de FormField `id`, `aria-invalid` y `aria-describedby`, que pasan al input.
 */
export default function BuscadorProducto({ id, valor, onCambiar, onBlur, ref, ...aria }) {
  const [texto, setTexto] = useState("");
  const [editando, setEditando] = useState(false);
  const [abierto, setAbierto] = useState(false);
  const [activo, setActivo] = useState(-1);
  const [elegido, setElegido] = useState(null);

  const buscado = useRetardado(editando ? texto : "");
  const busqueda = useBuscarProductos(buscado);
  // Mientras se escribe, las sugerencias de una búsqueda anterior no se muestran.
  const largo = normalizar(texto).length;
  const vigente = editando && buscado === texto && busqueda.isSuccess;
  const buscando = editando && abierto && largo >= MINIMO_CARACTERES && !vigente;
  const sugerencias = vigente ? busqueda.data.registros : [];
  const listaVisible = abierto && sugerencias.length > 0;
  const opcionActiva = listaVisible ? sugerencias[activo] : undefined;

  const idLista = `${id}-sugerencias`;
  const idOpcion = (p) => `${id}-opcion-${p.id}`;
  // Si el formulario vacía el valor (por ejemplo al reiniciarse), el campo se vacía también.
  const nombreElegido =
    valor && elegido && String(elegido.id) === String(valor) ? elegido.nombre : "";

  useEffect(() => {
    if (opcionActiva)
      document.getElementById(idOpcion(opcionActiva))?.scrollIntoView?.({ block: "nearest" });
  });

  function aviso() {
    if (!editando || !abierto || largo === 0) return "";
    if (largo < MINIMO_CARACTERES) return `Escribe al menos ${MINIMO_CARACTERES} caracteres`;
    if (busqueda.isError) return "No se pudo buscar. Intenta de nuevo.";
    if (!vigente) return "Buscando…";
    if (sugerencias.length === 0) return "Sin coincidencias";
    if (busqueda.data.total > sugerencias.length) {
      return "Hay más coincidencias: escribe más para afinar";
    }
    return "";
  }

  function escribir(evento) {
    setTexto(evento.target.value);
    setEditando(true);
    setAbierto(true);
    setActivo(-1);
    if (valor) onCambiar("", null);
  }

  function elegir(producto) {
    setElegido(producto);
    onCambiar(String(producto.id), producto);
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
        // Con la lista abierta o una búsqueda en curso, Enter no envía el formulario.
        if (!listaVisible && !buscando) return;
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
        value={editando ? texto : nombreElegido}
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
