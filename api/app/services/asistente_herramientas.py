"""Herramientas de solo lectura que el asistente de consultas puede pedir (spec 006).

Claude no accede a la base: pide una herramienta por nombre, el servidor la ejecuta con las
mismas consultas y serializadores que usa la API (RN-9) y le devuelve el resultado en JSON.
Ninguna herramienta registra, modifica ni borra datos (RN-7).
"""

import json
from collections.abc import Callable
from datetime import date
from typing import Annotated, Any, Literal

from annotated_types import Gt
from pydantic import BaseModel, ConfigDict, Strict, StringConstraints, ValidationError

from app.errors import ErrorNegocio
from app.models import Entrada, Movimiento, Salida
from app.schemas import (
    entrada_a_dict,
    kardex_a_dict,
    monto,
    pagina_a_dict,
    producto_a_dict,
    salida_a_dict,
)
from app.services import consultas


class ErrorHerramienta(Exception):
    """La herramienta no pudo responder; el mensaje se le devuelve a Claude para que lo explique."""


_Pagina = Annotated[int, Strict(), Gt(0)]


def _texto_opcional(maximo: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, max_length=maximo)] | None


class _Parametros(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _BuscarProductos(_Parametros):
    texto: _texto_opcional(120) = None
    pagina: _Pagina = 1


class _VerKardex(_Parametros):
    producto_id: Annotated[int, Strict(), Gt(0)]
    pagina: _Pagina = 1


class _BuscarMovimientos(_Parametros):
    tipo: Literal["entrada", "salida"]
    proveedor: _texto_opcional(120) = None
    nro_factura: _texto_opcional(30) = None
    desde: date | None = None
    hasta: date | None = None
    pagina: _Pagina = 1


class _SinParametros(_Parametros):
    pass


def _buscar_productos(p: _BuscarProductos) -> dict[str, Any]:
    pagina = consultas.listar_productos(p.pagina, p.texto or None)
    return pagina_a_dict(pagina, lambda fila: producto_a_dict(*fila))


def _ver_kardex(p: _VerKardex) -> dict[str, Any]:
    return kardex_a_dict(*consultas.kardex(p.producto_id, p.pagina))


def _entrada_con_codigo(entrada: Entrada) -> dict[str, Any]:
    return {**entrada_a_dict(entrada), "producto_codigo": entrada.producto.codigo}


def _salida_con_codigo(fila: tuple[Salida, Movimiento]) -> dict[str, Any]:
    salida, movimiento = fila
    return {**salida_a_dict(salida, movimiento), "producto_codigo": salida.producto.codigo}


def _buscar_movimientos(p: _BuscarMovimientos) -> dict[str, Any]:
    if p.tipo == "salida":
        if p.proveedor or p.nro_factura:
            raise ErrorHerramienta("Los filtros proveedor y nro_factura solo se usan con entradas.")
        pagina = consultas.listar_salidas(p.pagina, p.desde, p.hasta)
        return pagina_a_dict(pagina, _salida_con_codigo)
    pagina = consultas.buscar_entradas(
        p.pagina, p.proveedor or None, p.nro_factura or None, p.desde, p.hasta
    )
    return pagina_a_dict(pagina, _entrada_con_codigo)


def _resumen_inventario(_: _SinParametros) -> dict[str, Any]:
    resumen = consultas.resumen_inventario()
    return {
        "productos": resumen.productos,
        "valor_total": monto(resumen.valor_total),
        "por_categoria": [
            {"categoria": c.categoria, "productos": c.productos, "valor": monto(c.valor)}
            for c in resumen.por_categoria
        ],
        "sin_stock": [
            {"codigo": p.codigo, "nombre": p.nombre, "unidad": p.unidad} for p in resumen.sin_stock
        ],
    }


_PAGINA = {
    "type": "integer",
    "description": "Página de resultados, de 20 en 20. Empieza en 1.",
}
_FECHA = {"type": "string", "format": "date"}


def _definicion(nombre: str, descripcion: str, propiedades: dict, requeridos: list[str]) -> dict:
    return {
        "name": nombre,
        "description": descripcion,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": propiedades,
            "required": requeridos,
            "additionalProperties": False,
        },
    }


DEFINICIONES = [
    _definicion(
        "buscar_productos",
        "Busca productos por nombre o código, sin distinguir mayúsculas ni tildes, y devuelve "
        "su id, código, categoría, unidad, stock, costo promedio y valor actuales. Sin texto, "
        "lista todos en orden alfabético. Usa el id para ver_kardex.",
        {
            "texto": {"type": "string", "description": "Parte del nombre o del código."},
            "pagina": _PAGINA,
        },
        [],
    ),
    _definicion(
        "ver_kardex",
        "Devuelve el saldo actual de un producto y sus movimientos (entradas y salidas) en orden "
        "de registro, con cantidad, costo unitario, costo total y saldo después de cada uno.",
        {
            "producto_id": {"type": "integer", "description": "id del producto (no su código)."},
            "pagina": _PAGINA,
        },
        ["producto_id"],
    ),
    _definicion(
        "buscar_movimientos",
        "Lista entradas (compras) o salidas, de la más reciente a la más antigua. Las entradas "
        "incluyen proveedor, n.º de factura, fecha de compra, cantidad, costo unitario y "
        "subtotal; se filtran por proveedor o factura (texto parcial, sin mayúsculas ni tildes) "
        "y por fechas. Las salidas se filtran solo por fechas.",
        {
            "tipo": {"type": "string", "enum": ["entrada", "salida"]},
            "proveedor": {"type": "string", "description": "Solo para entradas."},
            "nro_factura": {"type": "string", "description": "Solo para entradas."},
            "desde": {**_FECHA, "description": "Fecha inicial incluida (AAAA-MM-DD)."},
            "hasta": {**_FECHA, "description": "Fecha final incluida (AAAA-MM-DD)."},
            "pagina": _PAGINA,
        },
        ["tipo"],
    ),
    _definicion(
        "resumen_inventario",
        "Devuelve la cantidad de productos, el valor total del inventario, el valor por "
        "categoría y la lista de productos sin stock.",
        {},
        [],
    ),
]

_HERRAMIENTAS: dict[str, tuple[type[_Parametros], Callable[[Any], dict[str, Any]]]] = {
    "buscar_productos": (_BuscarProductos, _buscar_productos),
    "ver_kardex": (_VerKardex, _ver_kardex),
    "buscar_movimientos": (_BuscarMovimientos, _buscar_movimientos),
    "resumen_inventario": (_SinParametros, _resumen_inventario),
}


def ejecutar(nombre: str, parametros: dict[str, Any]) -> str:
    """Ejecuta una herramienta y devuelve su resultado en JSON.

    Lanza ErrorHerramienta si la herramienta no existe, los parámetros no son válidos o la
    consulta falla por una regla de negocio (por ejemplo, un producto que no existe).
    """
    if nombre not in _HERRAMIENTAS:
        raise ErrorHerramienta(f"No existe la herramienta {nombre!r}.")
    esquema, funcion = _HERRAMIENTAS[nombre]
    try:
        resultado = funcion(esquema.model_validate(parametros))
    except ValidationError as exc:
        detalle = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'parámetros'}: {e['msg']}"
            for e in exc.errors()
        )
        raise ErrorHerramienta(f"Parámetros inválidos: {detalle}") from exc
    except ErrorNegocio as exc:
        raise ErrorHerramienta(exc.mensaje) from exc
    return json.dumps(resultado, ensure_ascii=False)
