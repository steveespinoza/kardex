import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _url_bd(variable: str) -> str | None:
    """Acepta la cadena tal como la entrega el proveedor y usa el driver psycopg 3."""
    url = os.environ.get(variable)
    if url and url.startswith(("postgresql://", "postgres://")):
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
    return url


def _origenes(valor: str) -> list[str]:
    """Orígenes permitidos para CORS, separados por comas. Tolera espacios y "/" final,
    porque el navegador envía el origen sin barra (https://kardex.vercel.app)."""
    return [o.strip().rstrip("/") for o in valor.split(",") if o.strip()]


class Config:
    SQLALCHEMY_DATABASE_URI = _url_bd("DATABASE_URL")
    # Neon suspende la base tras un tiempo sin uso: se verifica la conexión antes de usarla.
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 300}
    APP_TIMEZONE = os.environ.get("APP_TIMEZONE", "America/Lima")
    CORS_ORIGINS = _origenes(os.environ.get("CORS_ORIGINS", ""))
    # Asistente de consultas (spec 006). La credencial (ANTHROPIC_API_KEY) la lee el SDK
    # directamente del entorno: no se guarda en la configuración.
    CHAT_MODELO = os.environ.get("CHAT_MODELO", "claude-haiku-5-5")
    CHAT_ESFUERZO = os.environ.get("CHAT_ESFUERZO", "medium")
    TESTING = False


class TestConfig(Config):
    SQLALCHEMY_DATABASE_URI = _url_bd("TEST_DATABASE_URL")
    TESTING = True
