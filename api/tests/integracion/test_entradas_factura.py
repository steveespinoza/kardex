import pytest

from app.extensions import db
from app.models import Entrada, Movimiento
from tests.integracion.ayudas import HOY, crear_producto, entrada, error, producto_listado

CABECERA = {"proveedor": "Distribuidora Sur", "nro_factura": "F001-123", "fecha_compra": HOY}


def linea(producto_id, cantidad=10, costo="5.00", **extra):
    return {"producto_id": producto_id, "cantidad": cantidad, "costo_unitario": costo, **extra}


def factura(client, lineas, **cabecera):
    return client.post("/api/entradas/factura", json={**CABECERA, **cabecera, "lineas": lineas})


def no_se_guardo_nada(app):
    with app.app_context():
        assert db.session.query(Entrada).count() == 0
        assert db.session.query(Movimiento).count() == 0


def test_registra_una_entrada_por_linea_con_la_misma_cabecera(client):
    """CA-4 · RN-1, RN-2, RN-7"""
    arroz = crear_producto(client, "Arroz")
    azucar = crear_producto(client, "Azúcar")

    r = factura(client, [linea(arroz["id"], 10, "5.00"), linea(azucar["id"], 4, "3.25")])

    assert r.status_code == 201
    entradas = r.get_json()["entradas"]
    assert [e["codigo"] for e in entradas] == ["E-0001", "E-0002"]
    assert [e["producto_nombre"] for e in entradas] == ["Arroz", "Azúcar"]
    assert {(e["proveedor"], e["nro_factura"], e["fecha_compra"]) for e in entradas} == {
        ("Distribuidora Sur", "F001-123", HOY)
    }
    assert [e["subtotal"] for e in entradas] == ["50.00", "13.00"]
    a = producto_listado(client, arroz["id"])
    z = producto_listado(client, azucar["id"])
    assert (a["stock"], a["costo_promedio"]) == (10, "5.00")
    assert (z["stock"], z["costo_promedio"]) == (4, "3.25")


def test_el_kardex_muestra_la_entrada_de_la_factura(client):
    """CA-9"""
    arroz = crear_producto(client)
    factura(client, [linea(arroz["id"], 10, "5.00")])

    movimientos = client.get(f"/api/kardex/{arroz['id']}").get_json()["movimientos"]
    assert [(m["codigo"], m["tipo"], m["cantidad"], m["saldo_valor"]) for m in movimientos] == [
        ("E-0001", "entrada", 10, "50.00")
    ]


def test_aplica_el_promedio_sobre_el_saldo_vigente(client):
    """RN-3 · RN-8 de la spec 001"""
    arroz = crear_producto(client)
    entrada(client, arroz["id"], 10, "5.00")

    r = factura(client, [linea(arroz["id"], 10, "6.00")])

    assert r.status_code == 201
    p = producto_listado(client, arroz["id"])
    assert (p["stock"], p["costo_promedio"], p["valor"]) == (20, "5.50", "110.00")


def test_si_una_linea_es_invalida_no_guarda_ninguna(app, client):
    """CA-6 · RN-5"""
    arroz = crear_producto(client, "Arroz")
    azucar = crear_producto(client, "Azúcar")

    r = factura(client, [linea(arroz["id"]), linea(azucar["id"], 0)])

    assert r.status_code == 400
    assert "lineas.1.cantidad" in error(r)["detalle"]["campos"]
    no_se_guardo_nada(app)


def test_rechaza_producto_repetido(app, client):
    """CA-7 · RN-6"""
    arroz = crear_producto(client)

    r = factura(client, [linea(arroz["id"]), linea(arroz["id"], 2)])

    assert r.status_code == 400
    assert error(r)["codigo"] == "PRODUCTO_REPETIDO"
    assert error(r)["detalle"]["campos"] == {
        "lineas.1.producto_id": "Producto repetido en la factura"
    }
    no_se_guardo_nada(app)


@pytest.mark.parametrize(
    ("cabecera", "campo"),
    [({"proveedor": "  "}, "proveedor"), ({"fecha_compra": "2026-12-21"}, "fecha_compra")],
)
def test_rechaza_cabecera_invalida(app, client, cabecera, campo):
    """CA-8 · RN-1"""
    arroz = crear_producto(client)

    r = factura(client, [linea(arroz["id"])], **cabecera)

    assert r.status_code == 400
    assert campo in error(r)["detalle"]["campos"]
    no_se_guardo_nada(app)


@pytest.mark.parametrize("total", [0, 51])
def test_rechaza_lineas_fuera_de_rango(app, client, total):
    """CA-10 · RN-4, RN-9"""
    productos = [crear_producto(client, f"Producto {i:02d}") for i in range(total)]

    r = factura(client, [linea(p["id"]) for p in productos])

    assert r.status_code == 400
    assert "lineas" in error(r)["detalle"]["campos"]
    no_se_guardo_nada(app)


def test_acepta_cincuenta_lineas(client):
    """CA-10 · RN-9"""
    productos = [crear_producto(client, f"Producto {i:02d}") for i in range(50)]

    r = factura(client, [linea(p["id"], 1, "1.00") for p in productos])

    assert r.status_code == 201
    assert len(r.get_json()["entradas"]) == 50


def test_producto_inexistente_no_deja_guardada_la_linea_anterior(app, client):
    """RN-5"""
    arroz = crear_producto(client)

    r = factura(client, [linea(arroz["id"]), linea(9999)])

    assert r.status_code == 404
    assert error(r)["codigo"] == "PRODUCTO_NO_ENCONTRADO"
    assert "lineas.1.producto_id" in error(r)["detalle"]["campos"]
    no_se_guardo_nada(app)


@pytest.mark.parametrize("extra", [{"subtotal": "50.00"}, {"unidad": "kg"}])
def test_no_acepta_campos_calculados_por_el_servidor(client, extra):
    """RN-6 y RN-7 de la spec 001"""
    arroz = crear_producto(client)

    r = factura(client, [linea(arroz["id"], **extra)])

    assert r.status_code == 400
    assert any(c.startswith("lineas.0.") for c in error(r)["detalle"]["campos"])
