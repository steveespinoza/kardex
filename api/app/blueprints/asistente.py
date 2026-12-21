from flask import Blueprint, request

from app.schemas import ConversacionAsistente
from app.services import asistente

bp = Blueprint("asistente", __name__, url_prefix="/api/asistente")


@bp.post("")
def preguntar():
    conversacion = ConversacionAsistente.model_validate(request.get_json())
    return {"respuesta": asistente.responder(conversacion.mensajes)}
