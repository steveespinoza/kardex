"""Fixtures de integración contra el PostgreSQL de pruebas (TEST_DATABASE_URL).

Antes de cada prueba se vacían las tablas y se reinician las secuencias: los servicios
confirman transacciones reales y las secuencias de PostgreSQL no se revierten con un
ROLLBACK, así que no basta con envolver cada prueba en una transacción.
"""

import os
from pathlib import Path

import pytest
from flask_migrate import upgrade
from sqlalchemy import text

from app import create_app
from app.catalogos import CATEGORIAS_INICIALES
from app.config import TestConfig
from app.extensions import db

SECUENCIAS_DE_CODIGO = ("producto_codigo_seq", "entrada_codigo_seq", "salida_codigo_seq")
MIGRACIONES = Path(__file__).resolve().parents[2] / "migrations"


@pytest.fixture(scope="session")
def app():
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("Falta TEST_DATABASE_URL en api/.env: no se ejecutan pruebas de integración")
    aplicacion = create_app(TestConfig)
    with aplicacion.app_context():
        upgrade(directory=str(MIGRACIONES))
    return aplicacion


@pytest.fixture(autouse=True)
def bd_limpia(app, hoy):
    with app.app_context():
        # Las categorías iniciales las carga la migración: se conservan y se quitan las demás.
        tablas = ", ".join(
            t.name for t in reversed(db.metadata.sorted_tables) if t.name != "categoria"
        )
        with db.engine.begin() as conexion:
            conexion.execute(text(f"TRUNCATE {tablas} RESTART IDENTITY CASCADE"))
            conexion.execute(
                text('DELETE FROM categoria WHERE NOT (nombre COLLATE "C" = ANY(:iniciales))'),
                {"iniciales": list(CATEGORIAS_INICIALES)},
            )
            for secuencia in SECUENCIAS_DE_CODIGO:
                conexion.execute(text(f"ALTER SEQUENCE {secuencia} RESTART WITH 1"))
        yield
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()
