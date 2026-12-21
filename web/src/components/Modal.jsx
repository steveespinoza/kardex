import { useEffect, useId, useRef } from "react";
import { createPortal } from "react-dom";

const ENFOCABLES =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Ventana modal accesible: título asociado, foco en el primer campo del contenido,
 * foco atrapado al tabular, Esc para cerrar y regreso del foco al control que la abrió.
 */
export default function Modal({ abierto, titulo, onCerrar, children }) {
  const idTitulo = useId();
  const dialogo = useRef(null);
  const cuerpo = useRef(null);
  const cerrar = useRef(onCerrar);
  useEffect(() => {
    cerrar.current = onCerrar;
  });

  useEffect(() => {
    if (!abierto) return undefined;
    const anterior = document.activeElement;
    const primero = cuerpo.current.querySelector(ENFOCABLES);
    (primero ?? dialogo.current).focus();
    const desborde = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function alPresionar(evento) {
      if (evento.key === "Escape") {
        evento.preventDefault();
        cerrar.current();
        return;
      }
      if (evento.key !== "Tab") return;
      const elementos = [...dialogo.current.querySelectorAll(ENFOCABLES)];
      if (elementos.length === 0) return;
      const [inicio, fin] = [elementos[0], elementos[elementos.length - 1]];
      if (evento.shiftKey && document.activeElement === inicio) {
        evento.preventDefault();
        fin.focus();
      } else if (!evento.shiftKey && document.activeElement === fin) {
        evento.preventDefault();
        inicio.focus();
      }
    }

    document.addEventListener("keydown", alPresionar);
    return () => {
      document.removeEventListener("keydown", alPresionar);
      document.body.style.overflow = desborde;
      anterior?.focus?.();
    };
  }, [abierto]);

  if (!abierto) return null;

  return createPortal(
    <div className="modal-fondo">
      <div
        ref={dialogo}
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        tabIndex={-1}
      >
        <div className="modal-barra">
          <h2 id={idTitulo}>{titulo}</h2>
          <button type="button" className="modal-cerrar" aria-label="Cerrar" onClick={onCerrar}>
            ×
          </button>
        </div>
        <div ref={cuerpo} className="modal-cuerpo">
          {children}
        </div>
      </div>
    </div>,
    document.body,
  );
}
