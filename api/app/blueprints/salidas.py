from flask import Blueprint, request

from app.schemas import ParametrosLista, SalidaNueva, pagina_a_dict, salida_a_dict
from app.services import consultas, inventario

bp = Blueprint("salidas", __name__, url_prefix="/api/salidas")


@bp.get("")
def listar():
    params = ParametrosLista.model_validate(request.args.to_dict())
    pagina = consultas.listar_salidas(params.pagina)
    return pagina_a_dict(pagina, lambda fila: salida_a_dict(*fila))


@bp.post("")
def registrar():
    datos = SalidaNueva.model_validate(request.get_json())
    salida, movimiento = inventario.registrar_salida(**datos.model_dump())
    return salida_a_dict(salida, movimiento), 201
