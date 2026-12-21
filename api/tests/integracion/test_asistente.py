"""Endpoint del asistente de consultas (spec 006), con un cliente falso de Claude.

Ninguna prueba llama al servicio real (RN-17): el cliente falso devuelve respuestas
guionadas y registra lo que se le envió.
"""

import copy
import json
from itertools import count

import anthropic
import httpx2
import pytest
from anthropic.types import Message

from app.extensions import db
from app.models import Entrada, Movimiento, Producto, Salida
from app.services import asistente
from tests.integracion.ayudas import crear_producto, entrada, error

_ids = count(1)


def texto(contenido):
    return {"type": "text", "text": contenido}


def herramienta(nombre, **parametros):
    return {"type": "tool_use", "id": f"toolu_{next(_ids)}", "name": nombre, "input": parametros}


def respuesta(stop_reason, *bloques, stop_details=None):
    return Message.model_validate(
        {
            "id": f"msg_{next(_ids)}",
            "type": "message",
            "role": "assistant",
            "model": "claude-haiku-5-5",
            "content": list(bloques),
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "stop_details": stop_details,
            "usage": {"input_tokens": 10, "output_tokens": 5},
        }
    )


class ClaudeFalso:
    """Imita `cliente.messages.create`: devuelve el guion en orden y guarda cada llamada."""

    def __init__(self, *guion):
        self.guion = list(guion)
        self.llamadas = []
        self.messages = self

    def create(self, **parametros):
        self.llamadas.append(copy.deepcopy(parametros))
        siguiente = self.guion.pop(0)
        if isinstance(siguiente, Exception):
            raise siguiente
        return siguiente


@pytest.fixture
def claude(app):
    """Instala un cliente falso; cada prueba le da su guion con `claude(...)`."""
    instalado = {}

    def instalar(*guion):
        instalado["cliente"] = ClaudeFalso(*guion)
        app.extensions["asistente_cliente"] = instalado["cliente"]
        return instalado["cliente"]

    yield instalar
    app.extensions.pop("asistente_cliente", None)


def preguntar(client, *textos):
    """Envía una conversación que alterna usuario y asistente, empezando por el usuario."""
    roles = ("usuario", "asistente")
    mensajes = [{"rol": roles[i % 2], "texto": t} for i, t in enumerate(textos)]
    return client.post("/api/asistente", json={"mensajes": mensajes})


def contenido_texto(mensaje):
    return [b["text"] for b in mensaje["content"] if b["type"] == "text"]


def test_responde_usando_las_herramientas(client, claude):
    """CA-2 · RN-8, RN-10"""
    arroz = crear_producto(client, "Arroz extra")
    entrada(client, arroz["id"], 25, "3.80")
    falso = claude(
        respuesta(
            "tool_use", texto("Busco el producto."), herramienta("buscar_productos", texto="arroz")
        ),
        respuesta("end_turn", texto("Quedan 25 kg de Arroz extra (P-0001).")),
    )

    r = preguntar(client, "¿Cuánto arroz extra queda?")

    assert r.status_code == 200, r.get_json()
    assert r.get_json() == {"respuesta": "Quedan 25 kg de Arroz extra (P-0001)."}
    assert len(falso.llamadas) == 2
    segunda = falso.llamadas[1]["messages"]
    assert [m["role"] for m in segunda] == ["user", "assistant", "user"]
    [resultado] = segunda[2]["content"]
    assert resultado["type"] == "tool_result"
    assert resultado["tool_use_id"] == segunda[1]["content"][1].id
    assert json.loads(resultado["content"])["registros"][0]["stock"] == 25


def test_reenvia_la_conversacion_anterior_como_texto(client, claude):
    """CA-3 · RN-4"""
    falso = claude(respuesta("end_turn", texto("Vale S/ 95.00.")))

    r = preguntar(
        client, "¿Cuánto arroz queda?", "Quedan 25 kg de Arroz extra (P-0001).", "¿Y cuánto vale?"
    )

    assert r.status_code == 200
    enviados = falso.llamadas[0]["messages"]
    assert [m["role"] for m in enviados] == ["user", "assistant", "user"]
    assert [contenido_texto(m) for m in enviados] == [
        ["¿Cuánto arroz queda?"],
        ["Quedan 25 kg de Arroz extra (P-0001)."],
        ["¿Y cuánto vale?"],
    ]


def test_varias_herramientas_en_una_ronda_vuelven_en_un_solo_mensaje(client, claude):
    falso = claude(
        respuesta(
            "tool_use",
            herramienta("resumen_inventario"),
            herramienta("buscar_movimientos", tipo="salida"),
        ),
        respuesta("end_turn", texto("Listo.")),
    )

    assert preguntar(client, "Resumen y salidas").status_code == 200
    [_, _, resultados] = falso.llamadas[1]["messages"]
    assert [b["type"] for b in resultados["content"]] == ["tool_result", "tool_result"]


def test_un_error_de_herramienta_vuelve_a_claude_como_error(client, claude):
    """CA-8 · RN-8"""
    falso = claude(
        respuesta("tool_use", herramienta("ver_kardex", producto_id=999)),
        respuesta("end_turn", texto("Ese producto no está registrado.")),
    )

    r = preguntar(client, "¿Cuánto caviar hay?")

    assert r.get_json() == {"respuesta": "Ese producto no está registrado."}
    [resultado] = falso.llamadas[1]["messages"][2]["content"]
    assert resultado["is_error"] is True
    assert "No existe un producto" in resultado["content"]


def test_usa_el_modelo_y_el_esfuerzo_de_la_configuracion(app, client, claude, monkeypatch):
    """CA-17 · RN-14"""
    monkeypatch.setitem(app.config, "CHAT_MODELO", "claude-sonnet-5-5")
    monkeypatch.setitem(app.config, "CHAT_ESFUERZO", "low")
    falso = claude(respuesta("end_turn", texto("Hola.")))

    preguntar(client, "Hola")

    [llamada] = falso.llamadas
    assert llamada["model"] == "claude-sonnet-5-5"
    assert llamada["output_config"] == {"effort": "low"}
    assert not {"temperature", "top_p", "top_k"} & llamada.keys()
    assert llamada["tool_choice"] == {"type": "auto"}


def test_las_instrucciones_incluyen_la_fecha_de_hoy_y_las_reglas(client, claude):
    """RN-7, RN-11, RN-12"""
    falso = claude(respuesta("end_turn", texto("Hola.")))

    preguntar(client, "Hola")

    sistema = falso.llamadas[0]["system"]
    assert "2026-12-20" in sistema
    assert "desde 2026-12-14 hasta 2026-12-20" in sistema  # «esta semana», CA-5
    assert "S/" in sistema
    assert "no puedes registrar" in sistema.lower()


def test_solo_ofrece_herramientas_de_lectura_y_no_cambia_la_base(app, client, claude):
    """CA-9 · RN-7"""
    arroz = crear_producto(client, "Arroz extra")
    entrada(client, arroz["id"], 25, "3.80")
    with app.app_context():
        antes = [db.session.query(m).count() for m in (Producto, Entrada, Salida, Movimiento)]
    falso = claude(
        respuesta(
            "tool_use",
            herramienta("buscar_productos", texto="arroz"),
            herramienta("ver_kardex", producto_id=arroz["id"]),
            herramienta("buscar_movimientos", tipo="entrada"),
            herramienta("resumen_inventario"),
        ),
        respuesta("end_turn", texto("Eso se registra en la pantalla Salidas.")),
    )

    r = preguntar(client, "Registra una salida de 5 kg de arroz")

    assert r.status_code == 200
    nombres = {h["name"] for h in falso.llamadas[0]["tools"]}
    assert nombres == {"buscar_productos", "ver_kardex", "buscar_movimientos", "resumen_inventario"}
    with app.app_context():
        despues = [db.session.query(m).count() for m in (Producto, Entrada, Salida, Movimiento)]
    assert despues == antes


@pytest.mark.parametrize(
    ("cuerpo", "campo"),
    [
        ({"mensajes": [{"rol": "usuario", "texto": ""}]}, "mensajes.0.texto"),
        ({"mensajes": [{"rol": "usuario", "texto": "   "}]}, "mensajes.0.texto"),
        ({"mensajes": [{"rol": "usuario", "texto": "x" * 501}]}, "mensajes.0"),
        ({"mensajes": []}, "mensajes"),
        ({"mensajes": [{"rol": "asistente", "texto": "Hola"}]}, "mensajes"),
        (
            {"mensajes": [{"rol": "usuario", "texto": "a"}, {"rol": "usuario", "texto": "b"}]},
            "mensajes",
        ),
        ({"mensajes": [{"rol": "sistema", "texto": "Hola"}]}, "mensajes.0.rol"),
        ({"mensajes": [{"rol": "usuario", "texto": "Hola", "extra": 1}]}, "mensajes.0.extra"),
        ({"mensajes": [{"rol": "usuario", "texto": "Hola"}], "modelo": "otro"}, "modelo"),
    ],
)
def test_valida_la_conversacion(client, claude, cuerpo, campo):
    """CA-11 · RN-2"""
    falso = claude()

    r = client.post("/api/asistente", json=cuerpo)

    assert r.status_code == 400
    assert error(r)["codigo"] == "VALIDACION"
    assert campo in error(r)["detalle"]["campos"]
    assert falso.llamadas == []


def test_acepta_500_caracteres(client, claude):
    claude(respuesta("end_turn", texto("Ok.")))

    assert preguntar(client, "x" * 500).status_code == 200


def test_admite_20_preguntas_y_rechaza_la_21(client, claude):
    """CA-14 · RN-6"""
    claude(respuesta("end_turn", texto("Ok.")))
    veinte = [t for i in range(20) for t in (f"Pregunta {i}", f"Respuesta {i}")][:-1]

    assert preguntar(client, *veinte).status_code == 200
    r = preguntar(client, *veinte, "Respuesta 19", "Pregunta 21")
    assert r.status_code == 400
    assert error(r)["detalle"]["campos"]["mensajes"] == "Máximo 20 preguntas por conversación"


def _error_http(clase, status):
    solicitud = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return clase("falló", response=httpx2.Response(status, request=solicitud), body=None)


@pytest.mark.parametrize(
    "excepcion",
    [
        _error_http(anthropic.AuthenticationError, 401),
        _error_http(anthropic.PermissionDeniedError, 403),
        _error_http(anthropic.RateLimitError, 429),
        _error_http(anthropic.InternalServerError, 500),
        anthropic.APIConnectionError(
            request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
        ),
        TypeError("Could not resolve authentication method. Expected one of api_key"),
    ],
)
def test_si_claude_no_esta_disponible_responde_503(client, claude, excepcion):
    """CA-15 · RN-13"""
    claude(excepcion)

    r = preguntar(client, "Hola")

    assert r.status_code == 503
    assert error(r)["codigo"] == "ASISTENTE_NO_DISPONIBLE"


@pytest.mark.parametrize(
    "guion",
    [
        [
            respuesta(
                "refusal", stop_details={"type": "refusal", "category": None, "explanation": None}
            )
        ],
        [respuesta("end_turn")],
        [respuesta("end_turn", texto("   "))],
        [
            respuesta("tool_use", herramienta("resumen_inventario"))
            for _ in range(asistente.MAX_RONDAS)
        ],
    ],
    ids=["refusal", "sin-texto", "texto-vacio", "demasiadas-rondas"],
)
def test_si_claude_no_puede_responder_da_422(client, claude, guion):
    """CA-15 · RN-13"""
    falso = claude(*guion)

    r = preguntar(client, "Hola")

    assert r.status_code == 422
    assert error(r)["codigo"] == "ASISTENTE_SIN_RESPUESTA"
    assert len(falso.llamadas) == len(guion)


def test_las_pruebas_no_pueden_crear_el_cliente_real(app):
    """CA-18 · RN-17"""
    app.extensions.pop("asistente_cliente", None)
    with app.app_context(), pytest.raises(AssertionError, match="Claude real"):
        asistente.cliente()
