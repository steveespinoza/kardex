import { useState } from "react";

import Alert from "../components/Alert";
import FormField from "../components/FormField";
import { usePreguntar } from "../hooks/consultas";

// Límites de la spec 006 (RN-2, RN-6); el servidor también los valida.
const MAXIMO_CARACTERES = 500;
const MAXIMO_PREGUNTAS = 20;

const AUTORES = { usuario: "Tú", asistente: "Asistente" };

/**
 * Asistente de consultas (spec 006). La conversación vive solo en esta pantalla: se pierde al
 * recargar o con «Nueva conversación» (RN-5) y se reenvía completa en cada pregunta (RN-4).
 */
export default function Asistente() {
  const [mensajes, setMensajes] = useState([]);
  const [texto, setTexto] = useState("");
  const [error, setError] = useState(null);
  const preguntar = usePreguntar();

  const pregunta = texto.trim();
  const preguntas = mensajes.filter((m) => m.rol === "usuario").length;
  const enLimite = preguntas >= MAXIMO_PREGUNTAS;
  const demasiadoLarga = pregunta.length > MAXIMO_CARACTERES;
  const puedeEnviar = pregunta.length > 0 && !demasiadoLarga && !enLimite && !preguntar.isPending;

  async function enviar(evento) {
    evento?.preventDefault();
    if (!puedeEnviar) return;
    const anterior = mensajes;
    const conversacion = [...anterior, { rol: "usuario", texto: pregunta }];
    setError(null);
    setMensajes(conversacion);
    setTexto("");
    try {
      const { respuesta } = await preguntar.mutateAsync(conversacion);
      setMensajes([...conversacion, { rol: "asistente", texto: respuesta }]);
    } catch (fallo) {
      // RN-13: la pregunta vuelve a la caja para poder reintentar.
      setMensajes(anterior);
      setTexto(pregunta);
      setError(fallo.message);
    }
  }

  function alPresionarTecla(evento) {
    if (evento.key === "Enter" && !evento.shiftKey) enviar(evento);
  }

  function nuevaConversacion() {
    setMensajes([]);
    setError(null);
  }

  return (
    <section className="asistente">
      <h2>Asistente</h2>
      <p className="asistente-intro">
        Pregunta por el stock, los costos, las compras o las salidas. El asistente solo consulta: no
        registra ni modifica nada.
      </p>
      <div className="barra-acciones">
        <button
          type="button"
          className="boton boton-secundario"
          onClick={nuevaConversacion}
          disabled={mensajes.length === 0 || preguntar.isPending}
        >
          Nueva conversación
        </button>
      </div>
      <Alert tipo="error">{error}</Alert>
      <div className="conversacion">
        {mensajes.length === 0 && <p className="estado">Aún no hay preguntas.</p>}
        <ol aria-label="Conversación">
          {mensajes.map((mensaje, i) => (
            <li key={i} className={`mensaje mensaje-${mensaje.rol}`}>
              <span className="mensaje-autor">{AUTORES[mensaje.rol]}</span>
              <p>{mensaje.texto}</p>
            </li>
          ))}
        </ol>
        {preguntar.isPending && (
          <p className="mensaje-pensando" role="status">
            Pensando…
          </p>
        )}
      </div>
      {enLimite && (
        <Alert tipo="aviso">
          Llegaste a {MAXIMO_PREGUNTAS} preguntas. Inicia una nueva conversación para seguir.
        </Alert>
      )}
      <form className="asistente-formulario" onSubmit={enviar} noValidate>
        <FormField
          id="pregunta"
          etiqueta="Tu pregunta"
          ayuda={`${pregunta.length}/${MAXIMO_CARACTERES}`}
          error={demasiadoLarga ? `Máximo ${MAXIMO_CARACTERES} caracteres` : undefined}
        >
          <textarea
            rows={3}
            value={texto}
            onChange={(evento) => setTexto(evento.target.value)}
            onKeyDown={alPresionarTecla}
            disabled={enLimite}
          />
        </FormField>
        <button className="boton" type="submit" disabled={!puedeEnviar}>
          Enviar
        </button>
      </form>
    </section>
  );
}
