from flask import Blueprint, request

from app.schemas import ParametrosKardex, kardex_a_dict
from app.services import consultas

bp = Blueprint("kardex", __name__, url_prefix="/api/kardex")


@bp.get("/<int:producto_id>")
def obtener(producto_id: int):
    params = ParametrosKardex.model_validate(request.args.to_dict())
    return kardex_a_dict(
        *consultas.kardex(producto_id, params.pagina, params.desde, params.hasta, params.tipo)
    )
