from flask import Blueprint, request

from app.schemas import ParametrosProductos, ProductoNuevo, pagina_a_dict, producto_a_dict
from app.services import consultas, inventario

bp = Blueprint("productos", __name__, url_prefix="/api/productos")


@bp.get("")
def listar():
    params = ParametrosProductos.model_validate(request.args.to_dict())
    pagina = consultas.listar_productos(params.pagina, params.q)
    return pagina_a_dict(pagina, lambda fila: producto_a_dict(*fila))


@bp.post("")
def crear():
    datos = ProductoNuevo.model_validate(request.get_json())
    producto = inventario.crear_producto(**datos.model_dump())
    return producto_a_dict(producto, inventario.SALDO_INICIAL), 201
