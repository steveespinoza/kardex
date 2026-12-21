"""Listas de solo lectura para los desplegables: unidades fijas y categorías de la base."""

from flask import Blueprint

from app.catalogos import UNIDADES
from app.schemas import categoria_a_dict
from app.services import consultas

bp = Blueprint("catalogos", __name__, url_prefix="/api")


@bp.get("/unidades")
def unidades():
    return list(UNIDADES)


@bp.get("/categorias")
def categorias():
    return [categoria_a_dict(c) for c in consultas.listar_categorias()]
