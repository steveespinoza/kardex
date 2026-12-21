from flask import Flask
from flask_cors import CORS

from app import models  # noqa: F401  (registra los modelos para las migraciones)
from app.cli import registrar_comandos
from app.config import Config
from app.errors import registrar_manejadores
from app.extensions import db, migrate


def create_app(config: type[Config] = Config) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config)
    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError(
            "Falta DATABASE_URL (o TEST_DATABASE_URL en pruebas). Ver api/.env.example"
        )

    app.json.ensure_ascii = False
    app.json.sort_keys = False

    db.init_app(app)
    migrate.init_app(app, db)
    if app.config["CORS_ORIGINS"]:
        CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from app.blueprints import asistente, catalogos, entradas, kardex, productos, salidas

    for modulo in (productos, catalogos, entradas, salidas, kardex, asistente):
        app.register_blueprint(modulo.bp)

    registrar_manejadores(app)
    registrar_comandos(app)
    return app
