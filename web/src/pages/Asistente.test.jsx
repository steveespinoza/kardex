import { screen, within } from "@testing-library/react";

import { responder } from "../test/manejadores";
import { renderizar } from "../test/renderizar";
import { servidor } from "../test/servidor";
import Asistente from "./Asistente";

const NO_DISPONIBLE = {
  error: {
    codigo: "ASISTENTE_NO_DISPONIBLE",
    mensaje: "El asistente no está disponible en este momento. Intenta de nuevo más tarde.",
    detalle: {},
  },
};

function abrir(responderCon, capturados = []) {
  servidor.use(responder.asistente(responderCon, capturados));
  return renderizar(<Asistente />);
}

const caja = () => screen.getByLabelText("Tu pregunta");
const botonEnviar = () => screen.getByRole("button", { name: "Enviar" });
const conversacion = () => screen.getByRole("list", { name: "Conversación" });

async function escribir(usuario, texto) {
  await usuario.clear(caja());
  await usuario.click(caja());
  await usuario.paste(texto);
}

async function preguntar(usuario, texto) {
  await escribir(usuario, texto);
  await usuario.click(botonEnviar());
}

test("muestra la conversación vacía, la caja de texto y Enviar (CA-1)", () => {
  abrir();
  expect(screen.getByRole("heading", { level: 2, name: "Asistente" })).toBeInTheDocument();
  expect(screen.getByText("Aún no hay preguntas.")).toBeInTheDocument();
  expect(caja()).toHaveValue("");
  expect(botonEnviar()).toBeDisabled();
  expect(screen.getByText("0/500")).toBeInTheDocument();
});

test("envía la pregunta y muestra la respuesta (CA-2)", async () => {
  const capturados = [];
  const { usuario } = abrir(
    () => [{ respuesta: "Quedan 25 kg de Arroz extra (P-0001)." }],
    capturados,
  );

  await preguntar(usuario, "  ¿Cuánto arroz extra queda?  ");

  expect(await screen.findByText("Quedan 25 kg de Arroz extra (P-0001).")).toBeInTheDocument();
  const mensajes = within(conversacion()).getAllByRole("listitem");
  expect(mensajes.map((m) => m.textContent)).toEqual([
    "Tú¿Cuánto arroz extra queda?",
    "AsistenteQuedan 25 kg de Arroz extra (P-0001).",
  ]);
  expect(capturados).toEqual([
    { mensajes: [{ rol: "usuario", texto: "¿Cuánto arroz extra queda?" }] },
  ]);
  expect(caja()).toHaveValue("");
});

test("reenvía la conversación anterior para las repreguntas (CA-3)", async () => {
  const capturados = [];
  const { usuario } = abrir(
    (cuerpo) => [{ respuesta: `Respuesta ${cuerpo.mensajes.length}` }],
    capturados,
  );

  await preguntar(usuario, "¿Cuánto arroz queda?");
  await screen.findByText("Respuesta 1");
  await preguntar(usuario, "¿Y cuánto vale?");
  await screen.findByText("Respuesta 3");

  expect(capturados[1].mensajes).toEqual([
    { rol: "usuario", texto: "¿Cuánto arroz queda?" },
    { rol: "asistente", texto: "Respuesta 1" },
    { rol: "usuario", texto: "¿Y cuánto vale?" },
  ]);
});

test("mientras espera muestra «Pensando…» y no deja enviar otra (CA-12)", async () => {
  let liberar;
  const { usuario } = abrir(
    () =>
      new Promise((resolver) => {
        liberar = () => resolver([{ respuesta: "Listo." }]);
      }),
  );

  await preguntar(usuario, "Primera");
  expect(await screen.findByText("Pensando…")).toBeInTheDocument();
  await escribir(usuario, "Segunda");
  expect(botonEnviar()).toBeDisabled();
  expect(screen.getByRole("button", { name: "Nueva conversación" })).toBeDisabled();

  liberar();
  expect(await screen.findByText("Listo.")).toBeInTheDocument();
  expect(screen.queryByText("Pensando…")).not.toBeInTheDocument();
  expect(botonEnviar()).toBeEnabled();
});

test("no envía una pregunta vacía, de solo espacios o de más de 500 caracteres (CA-11)", async () => {
  const capturados = [];
  const { usuario } = abrir(undefined, capturados);

  await escribir(usuario, "    ");
  expect(botonEnviar()).toBeDisabled();
  await usuario.keyboard("{Enter}");

  await escribir(usuario, "x".repeat(501));
  expect(botonEnviar()).toBeDisabled();
  expect(screen.getByRole("alert")).toHaveTextContent("Máximo 500 caracteres");
  expect(screen.getByText("501/500")).toBeInTheDocument();

  await escribir(usuario, "x".repeat(500));
  expect(botonEnviar()).toBeEnabled();
  expect(capturados).toEqual([]);
});

test("Enter envía y Mayús+Enter agrega un salto de línea", async () => {
  const capturados = [];
  const { usuario } = abrir(undefined, capturados);

  await usuario.click(caja());
  await usuario.keyboard("Línea 1{Shift>}{Enter}{/Shift}Línea 2");
  expect(caja()).toHaveValue("Línea 1\nLínea 2");
  await usuario.keyboard("{Enter}");

  expect(await screen.findByText("Listo.")).toBeInTheDocument();
  expect(capturados[0].mensajes[0].texto).toBe("Línea 1\nLínea 2");
});

test("Nueva conversación vacía la conversación (CA-13)", async () => {
  const capturados = [];
  const { usuario } = abrir(undefined, capturados);
  await preguntar(usuario, "Hola");
  await screen.findByText("Listo.");

  await usuario.click(screen.getByRole("button", { name: "Nueva conversación" }));

  expect(screen.getByText("Aún no hay preguntas.")).toBeInTheDocument();
  await preguntar(usuario, "Otra");
  await screen.findByText("Listo.");
  expect(capturados[1].mensajes).toEqual([{ rol: "usuario", texto: "Otra" }]);
});

test("después de 20 preguntas pide iniciar una conversación nueva (CA-14)", async () => {
  const capturados = [];
  const { usuario } = abrir((cuerpo) => [{ respuesta: `R${cuerpo.mensajes.length}` }], capturados);

  for (let i = 1; i <= 20; i += 1) {
    await preguntar(usuario, `Pregunta ${i}`);
    await screen.findByText(`R${2 * i - 1}`);
  }

  expect(screen.getByRole("status")).toHaveTextContent(
    "Llegaste a 20 preguntas. Inicia una nueva conversación para seguir.",
  );
  expect(caja()).toBeDisabled();
  expect(botonEnviar()).toBeDisabled();
  expect(capturados).toHaveLength(20);

  await usuario.click(screen.getByRole("button", { name: "Nueva conversación" }));
  expect(caja()).toBeEnabled();
});

test("si el asistente falla, muestra el error y conserva la pregunta (CA-15)", async () => {
  const { usuario } = abrir(() => [NO_DISPONIBLE, 503]);

  await preguntar(usuario, "¿Cuánto arroz queda?");

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "El asistente no está disponible en este momento. Intenta de nuevo más tarde.",
  );
  expect(caja()).toHaveValue("¿Cuánto arroz queda?");
  expect(screen.getByText("Aún no hay preguntas.")).toBeInTheDocument();
  expect(botonEnviar()).toBeEnabled();
});
