"""Herramientas de solo lectura del asistente de consultas (spec 006).

Las cifras que recibe el asistente deben ser las mismas que muestran Productos y Kardex
(RN-8, RN-9), así que se comparan con las respuestas de la API.
"""

import json

import pytest

from app.services import asistente_herramientas as herramientas
from tests.integracion.ayudas import crear_producto, entrada, registros, salida


def ejecutar(nombre, **parametros):
    return json.loads(herramientas.ejecutar(nombre, parametros))


@pytest.fixture
def inventario(client):
    """Arroz con stock, Azúcar agotada y Aceite sin movimientos, en dos categorías."""
    arroz = crear_producto(client, "Arroz extra", "Abarrotes", "kg")
    azucar = crear_producto(client, "Azúcar rubia", "Abarrotes", "kg")
    aceite = crear_producto(client, "Aceite vegetal", "Bebidas", "litro")
    entrada(
        client,
        arroz["id"],
        20,
        "3.50",
        proveedor="Distribuidora Lima",
        nro_factura="F001-100",
        fecha_compra="2026-12-01",
    )
    entrada(
        client,
        arroz["id"],
        10,
        "4.10",
        proveedor="Comercial Ñaña",
        nro_factura="F002-9",
        fecha_compra="2026-12-05",
    )
    entrada(
        client,
        azucar["id"],
        5,
        "2.80",
        proveedor="Distribuidora Lima",
        nro_factura="F001-101",
        fecha_compra="2026-12-06",
    )
    salida(client, arroz["id"], 4, fecha_salida="2026-12-10")
    salida(client, azucar["id"], 5, fecha_salida="2026-12-15")
    salida(client, arroz["id"], 6, fecha_salida="2026-12-20")
    return {"arroz": arroz, "azucar": azucar, "aceite": aceite}


def test_buscar_productos_da_las_mismas_cifras_que_productos(client, inventario):
    """CA-2 · RN-9, RN-10"""
    resultado = ejecutar("buscar_productos", texto="arroz")

    assert resultado["registros"] == registros(client, "/api/productos?q=arroz")
    [arroz] = resultado["registros"]
    assert (arroz["codigo"], arroz["stock"], arroz["unidad"]) == ("P-0001", 20, "kg")
    assert (resultado["total"], resultado["paginas"]) == (1, 1)


def test_buscar_productos_sin_texto_lista_todos(client, inventario):
    resultado = ejecutar("buscar_productos")

    assert resultado["registros"] == registros(client, "/api/productos")
    assert resultado["total"] == 3


def test_ver_kardex_da_lo_mismo_que_kardex(client, inventario):
    """RN-9, RN-10"""
    arroz = inventario["arroz"]["id"]

    assert (
        ejecutar("ver_kardex", producto_id=arroz) == client.get(f"/api/kardex/{arroz}").get_json()
    )


def test_ver_kardex_de_un_producto_inexistente_es_error(inventario):
    """CA-8 · RN-8"""
    with pytest.raises(herramientas.ErrorHerramienta, match="No existe un producto"):
        ejecutar("ver_kardex", producto_id=999)


def test_salidas_de_un_rango_de_fechas(inventario):
    """CA-5 · RN-10"""
    resultado = ejecutar(
        "buscar_movimientos", tipo="salida", desde="2026-12-14", hasta="2026-12-20"
    )

    assert [s["codigo"] for s in resultado["registros"]] == ["S-0003", "S-0002"]
    assert [s["producto_codigo"] for s in resultado["registros"]] == ["P-0001", "P-0002"]
    assert resultado["registros"][0]["fecha_salida"] == "2026-12-20"
    assert resultado["total"] == 2


def test_salidas_sin_filtros_son_todas_de_la_mas_reciente_a_la_mas_antigua(inventario):
    resultado = ejecutar("buscar_movimientos", tipo="salida")

    assert [s["codigo"] for s in resultado["registros"]] == ["S-0003", "S-0002", "S-0001"]


def test_entradas_de_un_proveedor_sin_mayusculas_ni_tildes(inventario):
    """CA-6 · RN-10"""
    resultado = ejecutar("buscar_movimientos", tipo="entrada", proveedor="DISTRIBUIDORA LÍMA")

    assert [e["codigo"] for e in resultado["registros"]] == ["E-0003", "E-0001"]
    primera = resultado["registros"][1]
    assert primera["producto_codigo"] == "P-0001"
    assert (primera["proveedor"], primera["nro_factura"], primera["fecha_compra"]) == (
        "Distribuidora Lima",
        "F001-100",
        "2026-12-01",
    )
    assert (primera["cantidad"], primera["costo_unitario"], primera["subtotal"]) == (
        20,
        "3.50",
        "70.00",
    )


def test_la_n_no_coincide_con_la_enie_en_el_proveedor(inventario):
    assert ejecutar("buscar_movimientos", tipo="entrada", proveedor="nana")["total"] == 0
    assert ejecutar("buscar_movimientos", tipo="entrada", proveedor="ñaña")["total"] == 1


def test_entradas_de_una_factura(inventario):
    """CA-7 · RN-10"""
    resultado = ejecutar("buscar_movimientos", tipo="entrada", nro_factura="f002-9")

    [linea] = resultado["registros"]
    assert (linea["proveedor"], linea["fecha_compra"], linea["producto_nombre"]) == (
        "Comercial Ñaña",
        "2026-12-05",
        "Arroz extra",
    )


def test_entradas_de_un_rango_de_fechas(inventario):
    resultado = ejecutar(
        "buscar_movimientos", tipo="entrada", desde="2026-12-05", hasta="2026-12-05"
    )

    assert [e["codigo"] for e in resultado["registros"]] == ["E-0002"]


def test_proveedor_o_factura_en_salidas_es_error(inventario):
    with pytest.raises(herramientas.ErrorHerramienta, match="solo se usan con entradas"):
        ejecutar("buscar_movimientos", tipo="salida", proveedor="Distribuidora Lima")


def test_resumen_del_inventario(client, inventario):
    """CA-4 · RN-10"""
    resumen = ejecutar("resumen_inventario")
    productos = registros(client, "/api/productos")

    assert resumen["productos"] == 3
    assert resumen["valor_total"] == "74.00"
    assert resumen["valor_total"] == f"{sum(float(p['valor']) for p in productos):.2f}"
    assert resumen["sin_stock"] == [
        {"codigo": "P-0003", "nombre": "Aceite vegetal", "unidad": "litro"},
        {"codigo": "P-0002", "nombre": "Azúcar rubia", "unidad": "kg"},
    ]
    assert resumen["por_categoria"] == [
        {"categoria": "Abarrotes", "productos": 2, "valor": "74.00"},
        {"categoria": "Bebidas", "productos": 1, "valor": "0.00"},
    ]


def test_resumen_de_un_inventario_vacio():
    assert ejecutar("resumen_inventario") == {
        "productos": 0,
        "valor_total": "0.00",
        "por_categoria": [],
        "sin_stock": [],
    }


@pytest.mark.parametrize(
    ("nombre", "parametros"),
    [
        ("buscar_productos", {"pagina": 0}),
        ("buscar_productos", {"texto": "x" * 121}),
        ("buscar_productos", {"otro": 1}),
        ("ver_kardex", {}),
        ("ver_kardex", {"producto_id": "uno"}),
        ("buscar_movimientos", {"tipo": "ajuste"}),
        ("buscar_movimientos", {"tipo": "salida", "desde": "ayer"}),
        ("resumen_inventario", {"pagina": 2}),
        ("registrar_salida", {}),
    ],
)
def test_parametros_invalidos_son_error_de_herramienta(nombre, parametros):
    with pytest.raises(herramientas.ErrorHerramienta):
        herramientas.ejecutar(nombre, parametros)


def test_solo_hay_herramientas_de_lectura():
    """CA-9 · RN-7"""
    nombres = {d["name"] for d in herramientas.DEFINICIONES}

    assert nombres == {"buscar_productos", "ver_kardex", "buscar_movimientos", "resumen_inventario"}
    for definicion in herramientas.DEFINICIONES:
        assert definicion["strict"] is True
        assert definicion["input_schema"]["additionalProperties"] is False
