from flask import Blueprint, request

from app.schemas import EntradaNueva, FacturaNueva, entrada_a_dict
from app.services import consultas, inventario

bp = Blueprint("entradas", __name__, url_prefix="/api/entradas")


@bp.get("")
def listar():
    return [entrada_a_dict(e) for e in consultas.listar_entradas()]


@bp.post("")
def registrar():
    datos = EntradaNueva.model_validate(request.get_json())
    entrada = inventario.registrar_entrada(**datos.model_dump())
    return entrada_a_dict(entrada), 201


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
