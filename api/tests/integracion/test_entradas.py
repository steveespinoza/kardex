"""Reglas de una entrada (spec 001), registrada como factura de una línea (spec 005, RN-11)."""

import pytest

from tests.integracion.ayudas import crear_producto, entrada, error, producto_listado


def test_primera_entrada_fija_promedio(client):
    """CA-4 · RN-6, RN-7, RN-8"""
    arroz = crear_producto(client)
    r = entrada(client, arroz["id"], 10, "5.00")
    assert r.status_code == 201
    e = r.get_json()
    assert e["codigo"] == "E-0001"
    assert (e["unidad"], e["cantidad"], e["costo_unitario"], e["subtotal"]) == (
        "kg",
        10,
        "5.00",
        "50.00",
    )
    p = producto_listado(client, arroz["id"])
    assert (p["stock"], p["costo_promedio"], p["valor"]) == (10, "5.00", "50.00")


def test_segunda_entrada_recalcula_promedio(client):
    """CA-5 · RN-8"""
    arroz = crear_producto(client)
    entrada(client, arroz["id"], 10, "5.00")
    r = entrada(client, arroz["id"], 10, "6.00")
    assert r.get_json()["codigo"] == "E-0002"
    p = producto_listado(client, arroz["id"])
    assert (p["stock"], p["costo_promedio"], p["valor"]) == (20, "5.50", "110.00")


def test_acepta_costo_como_numero(client):
    arroz = crear_producto(client)
    r = entrada(client, arroz["id"], 2, 4.5)
    assert r.status_code == 201
    assert r.get_json()["subtotal"] == "9.00"


@pytest.mark.parametrize("cantidad", [0, -1, 2.5, "3", True, None])
def test_rechaza_cantidad_invalida(client, cantidad):
    """CA-10 · RN-4"""
    arroz = crear_producto(client)
    r = entrada(client, arroz["id"], cantidad)
    assert r.status_code == 400
    assert "lineas.0.cantidad" in error(r)["detalle"]["campos"]


@pytest.mark.parametrize("costo", ["0", "-1", "1.234", "abc", 0])
def test_rechaza_costo_invalido(client, costo):
    """CA-11 · RN-5"""
    arroz = crear_producto(client)
    r = entrada(client, arroz["id"], 1, costo)
    assert r.status_code == 400
    assert "lineas.0.costo_unitario" in error(r)["detalle"]["campos"]


def test_rechaza_fecha_futura(client):
    """CA-18 · RN-14"""
    arroz = crear_producto(client)
    r = entrada(client, arroz["id"], fecha_compra="2026-12-21")
    assert r.status_code == 400
    assert "fecha_compra" in error(r)["detalle"]["campos"]


def test_acepta_fecha_pasada(client):
    arroz = crear_producto(client)
    assert entrada(client, arroz["id"], fecha_compra="2026-11-30").status_code == 201


@pytest.mark.parametrize(
    "campo,valor", [("codigo", "E-9999"), ("unidad", "caja"), ("subtotal", "1.00")]
)
def test_rechaza_codigo_unidad_y_subtotal_del_cliente(client, campo, valor):
    """CA-12 · RN-1, RN-6, RN-7"""
    arroz = crear_producto(client)
    r = entrada(client, arroz["id"], **{campo: valor})
    assert r.status_code == 400
    assert f"lineas.0.{campo}" in error(r)["detalle"]["campos"]


@pytest.mark.parametrize("campo", ["proveedor", "nro_factura"])
def test_rechaza_textos_vacios(client, campo):
    arroz = crear_producto(client)
    r = entrada(client, arroz["id"], **{campo: "  "})
    assert r.status_code == 400
    assert campo in error(r)["detalle"]["campos"]


def test_permite_factura_repetida(client):
    """CA-19 · RN-16"""
    arroz = crear_producto(client, "Arroz")
    azucar = crear_producto(client, "Azúcar")
    assert entrada(client, arroz["id"], nro_factura="F001-123").status_code == 201
    assert entrada(client, azucar["id"], nro_factura="F001-123").status_code == 201


def test_producto_inexistente_404(client):
    """RN-3"""
    r = entrada(client, 999)
    assert r.status_code == 404
    assert error(r)["codigo"] == "PRODUCTO_NO_ENCONTRADO"


def test_montos_como_texto_con_dos_decimales(client):
    """RN-12"""
    arroz = crear_producto(client)
    e = entrada(client, arroz["id"], 3, "2.5").get_json()
    assert (e["costo_unitario"], e["subtotal"]) == ("2.50", "7.50")


# --- Operaciones retiradas (spec 005) -----------------------------------------------------


@pytest.mark.parametrize("metodo", ["get", "post"])
def test_ya_no_existe_la_ruta_de_entradas_sueltas(client, metodo):
    """CA-15 · RN-11, RN-12"""
    arroz = crear_producto(client)
    datos = {
        "producto_id": arroz["id"],
        "proveedor": "Distribuidora Sur",
        "nro_factura": "F001-123",
        "fecha_compra": "2026-12-20",
        "cantidad": 1,
        "costo_unitario": "1.00",
    }
    r = getattr(client, metodo)("/api/entradas", json=datos if metodo == "post" else None)
    assert r.status_code == 404
    assert error(r)["codigo"] == "NO_ENCONTRADO"
