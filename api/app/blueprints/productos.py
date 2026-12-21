from flask import Blueprint, request

from app.schemas import ProductoNuevo, producto_a_dict
from app.services import consultas, inventario

bp = Blueprint("productos", __name__, url_prefix="/api/productos")


@bp.get("")
def listar():
    return [producto_a_dict(p, saldo) for p, saldo in consultas.listar_productos()]


@bp.post("")
def crear():
    datos = ProductoNuevo.model_validate(request.get_json())
    producto = inventario.crear_producto(**datos.model_dump())
    return producto_a_dict(producto, inventario.SALDO_INICIAL), 201
