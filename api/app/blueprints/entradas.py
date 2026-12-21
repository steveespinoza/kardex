"""Entradas: solo se registran por factura (spec 002); no hay lista ni entrada suelta (spec 005)."""

from flask import Blueprint, request

from app.schemas import FacturaNueva, entrada_a_dict
from app.services import inventario

bp = Blueprint("entradas", __name__, url_prefix="/api/entradas")


@bp.post("/factura")
def registrar_factura():
    datos = FacturaNueva.model_validate(request.get_json())
    entradas = inventario.registrar_factura(
        datos.proveedor,
        datos.nro_factura,
        datos.fecha_compra,
        [inventario.LineaEntrada(**linea.model_dump()) for linea in datos.lineas],
    )
    return {"entradas": [entrada_a_dict(e) for e in entradas]}, 201
