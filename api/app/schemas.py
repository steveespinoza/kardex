"""Validación de lo que llega a la API y serialización de lo que sale.

- Los campos no esperados se rechazan: el cliente no decide código, unidad ni subtotal.
- Las cantidades son enteros estrictos: 5.0, "5" o true no se aceptan (RN-4).
- Los montos salen como texto con 2 decimales para no perder precisión en JSON (RN-12).
"""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Literal

from annotated_types import Gt
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    Strict,
    StringConstraints,
    ValidationInfo,
    field_validator,
    model_validator,
)

from app import fechas
from app.catalogos import UNIDADES
from app.models import Categoria, Entrada, Movimiento, Producto, Salida
from app.services.consultas import POR_PAGINA, Pagina, Periodo
from app.services.inventario import Saldo, a_centimos


def _texto(maximo: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=maximo)]


EnteroPositivo = Annotated[int, Strict(), Gt(0)]
CostoUnitario = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


def _no_futura(valor: date) -> date:
    if valor > fechas.hoy():
        raise ValueError("La fecha no puede ser posterior a hoy")
    return valor


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProductoNuevo(_Entrada):
    nombre: _texto(120)
    categoria_id: EnteroPositivo
    unidad: Literal[UNIDADES]


MAXIMO_LINEAS = 50


class LineaFactura(_Entrada):
    producto_id: EnteroPositivo
    cantidad: EnteroPositivo
    costo_unitario: CostoUnitario


class FacturaNueva(_Entrada):
    proveedor: _texto(120)
    nro_factura: _texto(30)
    fecha_compra: date
    lineas: Annotated[list[LineaFactura], Field(min_length=1, max_length=MAXIMO_LINEAS)]

    _fecha = field_validator("fecha_compra")(_no_futura)


class SalidaNueva(_Entrada):
    producto_id: EnteroPositivo
    fecha_salida: date
    cantidad: EnteroPositivo

    _fecha = field_validator("fecha_salida")(_no_futura)


MAXIMO_PREGUNTA = 500
MAXIMO_PREGUNTAS = 20


class MensajeAsistente(_Entrada):
    """Un mensaje de la conversación del asistente (spec 006)."""

    rol: Literal["usuario", "asistente"]
    texto: _texto(8000)

    @model_validator(mode="after")
    def _largo_de_la_pregunta(self) -> "MensajeAsistente":
        if self.rol == "usuario" and len(self.texto) > MAXIMO_PREGUNTA:
            raise ValueError(f"Máximo {MAXIMO_PREGUNTA} caracteres")  # RN-2
        return self


class ConversacionAsistente(_Entrada):
    """La conversación que envía la pantalla: alterna usuario y asistente y termina con la
    pregunta nueva del usuario (RN-4, RN-6)."""

    mensajes: list[MensajeAsistente]

    @field_validator("mensajes")
    @classmethod
    def _orden(cls, mensajes: list[MensajeAsistente]) -> list[MensajeAsistente]:
        if not mensajes:
            raise ValueError("La conversación no puede estar vacía")
        esperado = ["usuario" if i % 2 == 0 else "asistente" for i in range(len(mensajes))]
        if [m.rol for m in mensajes] != esperado or mensajes[-1].rol != "usuario":
            raise ValueError(
                "Los mensajes deben alternar usuario y asistente y terminar con una pregunta"
            )
        if sum(m.rol == "usuario" for m in mensajes) > MAXIMO_PREGUNTAS:
            raise ValueError(f"Máximo {MAXIMO_PREGUNTAS} preguntas por conversación")
        return mensajes


class ParametrosLista(BaseModel):
    """Parámetros de la URL de una lista paginada. Llegan como texto: no son estrictos."""

    model_config = ConfigDict(extra="ignore")

    pagina: Annotated[int, Gt(0)] = 1


class ParametrosProductos(ParametrosLista):
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None

    @field_validator("q")
    @classmethod
    def _vacia_es_ninguna(cls, valor: str | None) -> str | None:
        return valor or None


class ParametrosKardex(ParametrosLista):
    """Filtros del kardex (spec 007). «Hasta» se declara antes que «Desde» para que el error
    de un rango invertido quede en «Desde» (RN-3)."""

    hasta: date | None = None
    desde: date | None = None
    tipo: Literal["entrada", "salida"] | None = None

    @field_validator("hasta", "desde", "tipo", mode="before")
    @classmethod
    def _vacio_es_ninguno(cls, valor: Any) -> Any:
        return valor or None

    @field_validator("desde")
    @classmethod
    def _rango_valido(cls, desde: date | None, info: ValidationInfo) -> date | None:
        hasta = info.data.get("hasta")
        if desde and hasta and desde > hasta:
            raise ValueError("La fecha Desde no puede ser posterior a Hasta")
        return desde


def pagina_a_dict(pagina: Pagina, serializar: Callable[[Any], dict[str, Any]]) -> dict[str, Any]:
    """Sobre común de las listas paginadas (spec 005, RN-2)."""
    return {
        "registros": [serializar(registro) for registro in pagina.registros],
        "pagina": pagina.pagina,
        "por_pagina": POR_PAGINA,
        "total": pagina.total,
        "paginas": pagina.paginas,
    }


def monto(valor: Decimal) -> str:
    return str(a_centimos(valor))


def categoria_a_dict(categoria: Categoria) -> dict[str, Any]:
    return {"id": categoria.id, "nombre": categoria.nombre}


def producto_a_dict(producto: Producto, saldo: Saldo) -> dict[str, Any]:
    return {
        "id": producto.id,
        "codigo": producto.codigo,
        "nombre": producto.nombre,
        "categoria": producto.categoria.nombre,
        "categoria_id": producto.categoria_id,
        "unidad": producto.unidad,
        "stock": saldo.cantidad,
        "costo_promedio": monto(saldo.costo_promedio),
        "valor": monto(saldo.valor),
    }


def entrada_a_dict(entrada: Entrada) -> dict[str, Any]:
    return {
        "id": entrada.id,
        "codigo": entrada.codigo,
        "producto_id": entrada.producto_id,
        "producto_nombre": entrada.producto.nombre,
        "proveedor": entrada.proveedor,
        "nro_factura": entrada.nro_factura,
        "fecha_compra": entrada.fecha_compra.isoformat(),
        "cantidad": entrada.cantidad,
        "unidad": entrada.producto.unidad,
        "costo_unitario": monto(entrada.costo_unitario),
        "subtotal": monto(entrada.cantidad * entrada.costo_unitario),
    }


def salida_a_dict(salida: Salida, movimiento: Movimiento) -> dict[str, Any]:
    return {
        "id": salida.id,
        "codigo": salida.codigo,
        "producto_id": salida.producto_id,
        "producto_nombre": salida.producto.nombre,
        "fecha_salida": salida.fecha_salida.isoformat(),
        "cantidad": salida.cantidad,
        "unidad": salida.producto.unidad,
        "costo_unitario": monto(movimiento.costo_unitario),
        "costo_total": monto(movimiento.costo_total),
    }


def movimiento_a_dict(movimiento: Movimiento) -> dict[str, Any]:
    return {
        "codigo": movimiento.ref_codigo,
        "tipo": "entrada" if movimiento.tipo == "E" else "salida",
        "fecha": movimiento.fecha.isoformat(),
        "cantidad": movimiento.cantidad,
        "costo_unitario": monto(movimiento.costo_unitario),
        "costo_total": monto(movimiento.costo_total),
        "saldo_cantidad": movimiento.saldo_cantidad,
        "saldo_costo_promedio": monto(movimiento.saldo_costo_prom),
        "saldo_valor": monto(movimiento.saldo_valor),
    }


def _saldo_a_dict(saldo: Saldo) -> dict[str, Any]:
    return {
        "cantidad": saldo.cantidad,
        "costo_promedio": monto(saldo.costo_promedio),
        "valor": monto(saldo.valor),
    }


def periodo_a_dict(periodo: Periodo) -> dict[str, Any]:
    return {
        "saldo_inicial": _saldo_a_dict(periodo.saldo_inicial),
        "entradas": {"cantidad": periodo.entradas.cantidad, "valor": monto(periodo.entradas.valor)},
        "salidas": {"cantidad": periodo.salidas.cantidad, "valor": monto(periodo.salidas.valor)},
        "saldo_final": _saldo_a_dict(periodo.saldo_final),
        "fuera_de_orden": periodo.fuera_de_orden,
    }


def kardex_a_dict(
    producto: Producto, saldo: Saldo, pagina: Pagina, periodo: Periodo | None = None
) -> dict[str, Any]:
    """Producto con su saldo actual, una página de sus movimientos y, si se filtró por fecha,
    el resumen del periodo (spec 007)."""
    return {
        "producto": producto_a_dict(producto, saldo),
        "movimientos": pagina_a_dict(pagina, movimiento_a_dict),
        "periodo": periodo_a_dict(periodo) if periodo else None,
    }
