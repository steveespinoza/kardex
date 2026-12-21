import pytest

from tests.integracion.ayudas import (
    crear_producto,
    entrada,
    error,
    producto_listado,
    registros,
    salida,
)


@pytest.fixture
def arroz_con_saldo(client):
    """Arroz con 20 unidades a S/ 5.50 (valor S/ 110.00)."""
    arroz = crear_producto(client)
    entrada(client, arroz["id"], 10, "5.00")
    entrada(client, arroz["id"], 10, "6.00")
    return arroz


def test_salida_valoriza_al_promedio(client, arroz_con_saldo):
    """CA-6 · RN-9"""
    r = salida(client, arroz_con_saldo["id"], 5)
    assert r.status_code == 201
    s = r.get_json()
    assert s["codigo"] == "S-0001"
    assert (s["cantidad"], s["costo_unitario"], s["costo_total"]) == (5, "5.50", "27.50")
    p = producto_listado(client, arroz_con_saldo["id"])
    assert (p["stock"], p["costo_promedio"], p["valor"]) == (15, "5.50", "82.50")


def test_rechaza_salida_mayor_al_stock(client, arroz_con_saldo):
    """CA-7 · RN-10: se rechaza y no se guarda nada."""
    salida(client, arroz_con_saldo["id"], 5)
    r = salida(client, arroz_con_saldo["id"], 16)
    assert r.status_code == 409
    assert error(r)["codigo"] == "STOCK_INSUFICIENTE"
    assert error(r)["detalle"] == {"stock_disponible": 15}

    assert [s["codigo"] for s in registros(client, "/api/salidas")] == ["S-0001"]
    kardex = client.get(f"/api/kardex/{arroz_con_saldo['id']}").get_json()
    assert len(kardex["movimientos"]) == 3
    p = producto_listado(client, arroz_con_saldo["id"])
    assert (p["stock"], p["valor"]) == (15, "82.50")


def test_salida_total_deja_saldo_cero(client, arroz_con_saldo):
    """CA-8 · RN-11"""
    salida(client, arroz_con_saldo["id"], 5)
    r = salida(client, arroz_con_saldo["id"], 15)
    assert r.status_code == 201
    assert r.get_json()["costo_total"] == "82.50"
    p = producto_listado(client, arroz_con_saldo["id"])
    assert (p["stock"], p["valor"]) == (0, "0.00")


def test_rechaza_salida_sin_stock(client):
    """CA-9"""
    arroz = crear_producto(client)
    r = salida(client, arroz["id"], 1)
    assert r.status_code == 409
    assert error(r)["detalle"] == {"stock_disponible": 0}


@pytest.mark.parametrize("cantidad", [0, -1, 2.5, "3", True, None])
def test_rechaza_cantidad_invalida(client, arroz_con_saldo, cantidad):
    """CA-10 · RN-4"""
    r = salida(client, arroz_con_saldo["id"], cantidad)
    assert r.status_code == 400
    assert "cantidad" in error(r)["detalle"]["campos"]


def test_rechaza_fecha_futura(client, arroz_con_saldo):
    """CA-18 · RN-14"""
    r = salida(client, arroz_con_saldo["id"], 1, fecha_salida="2026-12-21")
    assert r.status_code == 400
    assert "fecha_salida" in error(r)["detalle"]["campos"]


def test_producto_inexistente_404(client):
    """RN-3"""
    r = salida(client, 999, 1)
    assert r.status_code == 404
    assert error(r)["codigo"] == "PRODUCTO_NO_ENCONTRADO"


def test_lista_la_mas_reciente_primero(client, arroz_con_saldo):
    salida(client, arroz_con_saldo["id"], 1)
    salida(client, arroz_con_saldo["id"], 2)
    lista = registros(client, "/api/salidas")
    assert [s["codigo"] for s in lista] == ["S-0002", "S-0001"]
    assert lista[0]["producto_nombre"] == "Arroz"
    assert lista[0]["costo_total"] == "11.00"
