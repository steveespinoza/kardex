from flask import Blueprint, request

from app.schemas import ParametrosLista, movimiento_a_dict, pagina_a_dict, producto_a_dict
from app.services import consultas

bp = Blueprint("kardex", __name__, url_prefix="/api/kardex")


@bp.get("/<int:producto_id>")
def obtener(producto_id: int):
    params = ParametrosLista.model_validate(request.args.to_dict())
    producto, saldo, pagina = consultas.kardex(producto_id, params.pagina)
    return {
        "producto": producto_a_dict(producto, saldo),
        "movimientos": pagina_a_dict(pagina, movimiento_a_dict),
    }
