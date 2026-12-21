from flask import Blueprint, request

from app.schemas import SalidaNueva, salida_a_dict
from app.services import consultas, inventario

bp = Blueprint("salidas", __name__, url_prefix="/api/salidas")


@bp.get("")
def listar():
    return [salida_a_dict(s, m) for s, m in consultas.listar_salidas()]


@bp.post("")
def registrar():
    datos = SalidaNueva.model_validate(request.get_json())
    salida, movimiento = inventario.registrar_salida(**datos.model_dump())
    return salida_a_dict(salida, movimiento), 201
