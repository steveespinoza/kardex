"""Errores de negocio y respuestas de error con formato único.

Toda respuesta de error tiene la forma:
    {"error": {"codigo": "...", "mensaje": "...", "detalle": {...}}}
"""

from typing import Any

from flask import Flask, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException


class ErrorNegocio(Exception):
    status = 400
    codigo = "ERROR_NEGOCIO"

    def __init__(self, mensaje: str, detalle: dict[str, Any] | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.detalle = detalle or {}


class ProductoNoEncontrado(ErrorNegocio):
    status = 404
    codigo = "PRODUCTO_NO_ENCONTRADO"

    def __init__(self, producto_id: int, campo: str | None = None):
        detalle: dict[str, Any] = {"producto_id": producto_id}
        if campo:
            detalle["campos"] = {campo: "El producto no existe"}
        super().__init__(f"No existe un producto con id {producto_id}.", detalle)


class CategoriaNoEncontrada(ErrorNegocio):
    status = 400
    codigo = "CATEGORIA_NO_ENCONTRADA"

    def __init__(self, categoria_id: int):
        super().__init__(
            f"No existe una categoría con id {categoria_id}.",
            {"campos": {"categoria_id": "Elige una categoría de la lista"}},
        )


class ProductoRepetido(ErrorNegocio):
    status = 400
    codigo = "PRODUCTO_REPETIDO"

    def __init__(self, campos: list[str]):
        super().__init__(
            "Un producto aparece más de una vez en la factura.",
            {"campos": {campo: "Producto repetido en la factura" for campo in campos}},
        )


class NombreDuplicado(ErrorNegocio):
    status = 409
    codigo = "NOMBRE_DUPLICADO"

    def __init__(self, nombre: str):
        super().__init__(
            f"Ya existe un producto llamado '{nombre}'.",
            {"campos": {"nombre": "Ya existe un producto con este nombre"}},
        )


class StockInsuficiente(ErrorNegocio):
    status = 409
    codigo = "STOCK_INSUFICIENTE"

    def __init__(self, solicitado: int, disponible: int):
        super().__init__(
            f"La cantidad solicitada ({solicitado}) supera el stock disponible ({disponible}).",
            {"stock_disponible": disponible},
        )


class AsistenteNoDisponible(ErrorNegocio):
    """El servicio de IA no responde, no está configurado o rechazó la credencial (RN-13)."""

    status = 503
    codigo = "ASISTENTE_NO_DISPONIBLE"

    def __init__(self):
        super().__init__(
            "El asistente no está disponible en este momento. Intenta de nuevo más tarde."
        )


class AsistenteSinRespuesta(ErrorNegocio):
    """El modelo no dio una respuesta utilizable para esta pregunta (RN-13)."""

    status = 422
    codigo = "ASISTENTE_SIN_RESPUESTA"

    def __init__(self):
        super().__init__("El asistente no pudo responder esa pregunta. Intenta reformularla.")


_MENSAJES_VALIDACION = {
    "missing": "Campo obligatorio",
    "extra_forbidden": "Campo no permitido",
    "int_type": "Debe ser un número entero",
    "int_parsing": "Debe ser un número entero",
    "int_from_float": "Debe ser un número entero",
    "greater_than": "Debe ser mayor que 0",
    "string_type": "Debe ser texto",
    "string_too_short": "No puede estar vacío",
    "decimal_type": "Debe ser un número",
    "decimal_parsing": "Debe ser un número",
    "decimal_max_places": "Máximo 2 decimales",
    "decimal_whole_digits": "Monto demasiado grande",
    "decimal_max_digits": "Monto demasiado grande",
    "finite_number": "Debe ser un número",
    "date_type": "Fecha inválida (AAAA-MM-DD)",
    "date_parsing": "Fecha inválida (AAAA-MM-DD)",
    "date_from_datetime_parsing": "Fecha inválida (AAAA-MM-DD)",
    "date_from_datetime_inexact": "Fecha inválida (AAAA-MM-DD)",
    "model_type": "Se esperaba un objeto JSON",
    "list_type": "Se esperaba una lista",
}


def _mensaje_campo(error: dict[str, Any]) -> str:
    tipo = error["type"]
    if tipo == "string_too_long":
        return f"Máximo {error['ctx']['max_length']} caracteres"
    if tipo == "too_short":
        return "Agrega al menos un producto"
    if tipo == "too_long":
        return f"Máximo {error['ctx']['max_length']} productos por factura"
    if tipo == "literal_error":
        return (
            "Elige una unidad de la lista" if error["loc"][-1] == "unidad" else "Valor no permitido"
        )
    if tipo == "value_error":
        return str(error["ctx"]["error"])
    return _MENSAJES_VALIDACION.get(tipo, error["msg"])


def _respuesta(status: int, codigo: str, mensaje: str, detalle: dict[str, Any] | None = None):
    cuerpo = {"error": {"codigo": codigo, "mensaje": mensaje, "detalle": detalle or {}}}
    return jsonify(cuerpo), status


def errores_de_validacion(exc: ValidationError) -> dict[str, str]:
    campos: dict[str, str] = {}
    for error in exc.errors():
        nombre = ".".join(str(p) for p in error["loc"]) or "cuerpo"
        campos.setdefault(nombre, _mensaje_campo(error))
    return campos


def registrar_manejadores(app: Flask) -> None:
    @app.errorhandler(ErrorNegocio)
    def _negocio(exc: ErrorNegocio):
        return _respuesta(exc.status, exc.codigo, exc.mensaje, exc.detalle)

    @app.errorhandler(ValidationError)
    def _validacion(exc: ValidationError):
        return _respuesta(
            400,
            "VALIDACION",
            "Hay datos inválidos en la solicitud.",
            {"campos": errores_de_validacion(exc)},
        )

    @app.errorhandler(HTTPException)
    def _http(exc: HTTPException):
        codigos = {
            400: "SOLICITUD_INVALIDA",
            404: "NO_ENCONTRADO",
            405: "METODO_NO_PERMITIDO",
            415: "SOLICITUD_INVALIDA",
        }
        mensajes = {
            400: "La solicitud no es un JSON válido.",
            404: "El recurso solicitado no existe.",
            405: "Método no permitido para este recurso.",
            415: "Se esperaba un cuerpo JSON (Content-Type: application/json).",
        }
        status = exc.code or 500
        return _respuesta(
            status,
            codigos.get(status, "ERROR_HTTP"),
            mensajes.get(status, exc.description or "Error en la solicitud."),
        )

    @app.errorhandler(Exception)
    def _inesperado(exc: Exception):
        app.logger.exception("Error inesperado")
        return _respuesta(500, "ERROR_INTERNO", "Ocurrió un error inesperado.")
