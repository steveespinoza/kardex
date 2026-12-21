import { useEffect, useState } from "react";

/** Devuelve `valor` cuando lleva `ms` milisegundos sin cambiar (evita una petición por tecla). */
export function useRetardado(valor, ms = 250) {
  const [retardado, setRetardado] = useState(valor);
  useEffect(() => {
    const temporizador = setTimeout(() => setRetardado(valor), ms);
    return () => clearTimeout(temporizador);
  }, [valor, ms]);
  return retardado;
}
