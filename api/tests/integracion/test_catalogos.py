import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.extensions import db

UNIDADES = ["unidad", "kg", "g", "litro", "ml", "metro", "caja", "paquete", "docena", "bolsa"]
CATEGORIAS_INICIALES = [
    "Abarrotes",
    "Bebidas",
    "Carnes y embutidos",
    "Cuidado personal",
    "Frutas y verduras",
    "Lácteos",
    "Limpieza",
    "Otros",
    "Panadería",
    "Snacks y golosinas",
]


def _insertar_categoria(app, nombre):
    with app.app_context(), db.engine.begin() as conexion:
        conexion.execute(text("INSERT INTO categoria (nombre) VALUES (:n)"), {"n": nombre})


def test_lista_las_10_unidades_en_su_orden(client):
    """CA-1 · RN-1"""
    assert client.get("/api/unidades").get_json() == UNIDADES


def test_lista_las_categorias_iniciales_en_orden_alfabetico(client):
    """CA-2 · RN-3, RN-7"""
    categorias = client.get("/api/categorias").get_json()
    assert [c["nombre"] for c in categorias] == CATEGORIAS_INICIALES
    assert all(isinstance(c["id"], int) for c in categorias)


def test_categoria_agregada_por_sql_aparece_en_su_lugar(app, client):
    """CA-7 · RN-4"""
    _insertar_categoria(app, "Mascotas")
    nombres = [c["nombre"] for c in client.get("/api/categorias").get_json()]
    assert nombres.index("Mascotas") == nombres.index("Limpieza") + 1


@pytest.mark.parametrize("nombre", ["abarrotes", "ABÁRROTES", " Abarrotes ", ""])
def test_la_base_rechaza_categorias_repetidas_o_vacias(app, nombre):
    """CA-8 · RN-6"""
    with pytest.raises(IntegrityError):
        _insertar_categoria(app, nombre)


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete"])
def test_no_hay_rutas_para_modificar_categorias(client, metodo):
    """CA-10 · RN-4"""
    r = getattr(client, metodo)("/api/categorias", json={"nombre": "Mascotas"})
    assert r.status_code == 405
