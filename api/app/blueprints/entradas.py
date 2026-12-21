from flask import Blueprint, request

from app.schemas import EntradaNueva, entrada_a_dict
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
