"""Paginación de 20 en 20 de Productos, Salidas y Kardex (spec 005)."""

import pytest

from tests.integracion.ayudas import error
from tests.integracion.masivo import insertar_movimientos, insertar_productos, insertar_salidas

RUTAS = ["/api/productos", "/api/salidas", "/api/kardex/{id}"]


def pagina(client, ruta, numero=None):
    sufijo = "" if numero is None else f"?pagina={numero}"
    r = client.get(ruta + sufijo)
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def test_productos_de_20_en_20_en_orden_alfabetico(app, client):
    """CA-1, CA-2 · RN-1, RN-2, RN-3"""
    nombres = [f"Producto {n:02d}" for n in range(45, 0, -1)]  # se insertan al revés
    insertar_productos(app, nombres)

    primera = pagina(client, "/api/productos")
    assert (primera["pagina"], primera["por_pagina"], primera["total"], primera["paginas"]) == (
        1,
        20,
        45,
        3,
    )
    assert [p["nombre"] for p in primera["registros"]] == [
        f"Producto {n:02d}" for n in range(1, 21)
    ]

    tercera = pagina(client, "/api/productos", 3)
    assert [p["nombre"] for p in tercera["registros"]] == [
        f"Producto {n:02d}" for n in range(41, 46)
    ]
    assert tercera["pagina"] == 3


def test_salidas_las_20_mas_recientes_primero(app, client):
    """CA-5 · RN-3"""
    [producto] = insertar_productos(app, ["Arroz"])
    insertar_salidas(app, producto, 30)

    primera = pagina(client, "/api/salidas")
    assert (primera["total"], primera["paginas"]) == (30, 2)
    assert [s["codigo"] for s in primera["registros"]] == [f"S-{n:04d}" for n in range(30, 10, -1)]
    segunda = pagina(client, "/api/salidas", 2)
    assert [s["codigo"] for s in segunda["registros"]] == [f"S-{n:04d}" for n in range(10, 0, -1)]


def test_kardex_pagina_movimientos_y_conserva_el_saldo_actual(app, client):
    """CA-8, CA-9 · RN-3, RN-7"""
    [producto] = insertar_productos(app, ["Arroz"])
    insertar_movimientos(app, producto, 25)

    primera = pagina(client, f"/api/kardex/{producto}")
    movs = primera["movimientos"]
    assert (movs["pagina"], movs["total"], movs["paginas"]) == (1, 25, 2)
    assert [m["codigo"] for m in movs["registros"]] == [f"E-{n:04d}" for n in range(1, 21)]
    assert primera["producto"]["stock"] == 25

    segunda = pagina(client, f"/api/kardex/{producto}", 2)
    assert [m["codigo"] for m in segunda["movimientos"]["registros"]] == [
        f"E-{n:04d}" for n in range(21, 26)
    ]
    assert segunda["producto"] == primera["producto"]


@pytest.mark.parametrize("ruta", RUTAS)
def test_pagina_fuera_de_rango_devuelve_vacio_con_el_total(app, client, ruta):
    """CA-10 · RN-8"""
    [producto] = insertar_productos(app, ["Arroz"])
    insertar_salidas(app, producto, 3)
    cuerpo = pagina(client, ruta.format(id=producto), 9)
    lista = cuerpo.get("movimientos", cuerpo)
    assert lista["registros"] == []
    assert lista["pagina"] == 9
    assert lista["total"] in (1, 3)
    assert lista["paginas"] == 1


@pytest.mark.parametrize("ruta", RUTAS)
@pytest.mark.parametrize(
    "valor,mensaje",
    [
        ("0", "Debe ser mayor que 0"),
        ("-1", "Debe ser mayor que 0"),
        ("a", "Debe ser un número entero"),
    ],
)
def test_rechaza_pagina_invalida(app, client, ruta, valor, mensaje):
    """CA-11 · RN-8"""
    [producto] = insertar_productos(app, ["Arroz"])
    r = client.get(ruta.format(id=producto) + f"?pagina={valor}")
    assert r.status_code == 400
    assert error(r)["codigo"] == "VALIDACION"
    assert error(r)["detalle"]["campos"] == {"pagina": mensaje}


def test_listas_vacias_tienen_una_pagina(client):
    """RN-4"""
    for ruta in ("/api/productos", "/api/salidas"):
        cuerpo = pagina(client, ruta)
        assert (cuerpo["registros"], cuerpo["total"], cuerpo["paginas"]) == ([], 0, 1)
