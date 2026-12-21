from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import current_app


def hoy() -> date:
    """Fecha actual en la zona horaria del negocio (APP_TIMEZONE), no la del servidor."""
    return datetime.now(ZoneInfo(current_app.config["APP_TIMEZONE"])).date()
