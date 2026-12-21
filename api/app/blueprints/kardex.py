from flask import Blueprint

from app.schemas import movimiento_a_dict, producto_a_dict
from app.services import consultas
from app.services.inventario import saldo_desde_movimiento

bp = Blueprint("kardex", __name__, url_prefix="/api/kardex")


@bp.get("/<int:producto_id>")
def obtener(producto_id: int):
    producto, movimientos = consultas.kardex(producto_id)
    saldo = saldo_desde_movimiento(movimientos[-1] if movimientos else None)
    return {
        "producto": producto_a_dict(producto, saldo),
        "movimientos": [movimiento_a_dict(m) for m in movimientos],
    }
