import pytest

from tests.integracion.ayudas import crear_producto, entrada, error, movimientos, salida
from tests.integracion.masivo import DIA, insertar_movimientos, insertar_productos


def test_kardex_lista_movimientos_con_saldos(client):
    """CA-14 · RN-13"""
    arroz = crear_producto(client)
    entrada(client, arroz["id"], 10, "5.00")
    entrada(client, arroz["id"], 10, "6.00")
    salida(client, arroz["id"], 5)

    kardex = client.get(f"/api/kardex/{arroz['id']}").get_json()
    assert kardex["producto"]["codigo"] == "P-0001"
    filas = [
        (
            m["codigo"],
            m["tipo"],
            m["cantidad"],
            m["costo_unitario"],
            m["costo_total"],
            m["saldo_cantidad"],
            m["saldo_costo_promedio"],
            m["saldo_valor"],
        )
        for m in kardex["movimientos"]["registros"]
    ]
    assert filas == [
        ("E-0001", "entrada", 10, "5.00", "50.00", 10, "5.00", "50.00"),
        ("E-0002", "entrada", 10, "6.00", "60.00", 20, "5.50", "110.00"),
        ("S-0001", "salida", 5, "5.50", "27.50", 15, "5.50", "82.50"),
    ]


def test_orden_de_registro_no_por_fecha(client):
    """CA-20 · RN-13"""
    arroz = crear_producto(client)
    entrada(client, arroz["id"], 10, "5.00", fecha_compra="2026-12-20")
    entrada(client, arroz["id"], 10, "6.00", fecha_compra="2026-12-15")

    movs = movimientos(client, arroz["id"])
    assert [(m["codigo"], m["fecha"]) for m in movs] == [
        ("E-0001", "2026-12-20"),
        ("E-0002", "2026-12-15"),
    ]
    assert movs[1]["saldo_costo_promedio"] == "5.50"


def test_kardex_de_producto_sin_movimientos(client):
    arroz = crear_producto(client)
    assert movimientos(client, arroz["id"]) == []


def test_producto_inexistente_404(client):
    r = client.get("/api/kardex/999")
    assert r.status_code == 404
    assert error(r)["codigo"] == "PRODUCTO_NO_ENCONTRADO"


# --- Filtros del kardex (spec 007) -------------------------------------------------------


def ejemplo(client):
    """El ejemplo de la spec 007: «Arroz extra» con cuatro movimientos."""
    arroz = crear_producto(client, "Arroz extra")
    entrada(client, arroz["id"], 20, "3.50", fecha_compra="2026-11-10")
    salida(client, arroz["id"], 5, fecha_salida="2026-11-25")
    entrada(client, arroz["id"], 10, "4.10", fecha_compra="2026-12-05")
    salida(client, arroz["id"], 6, fecha_salida="2026-12-15")
    return arroz["id"]


def filtrar(client, producto_id, **params):
    r = client.get(f"/api/kardex/{producto_id}", query_string=params)
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def codigos(kardex):
    return [m["codigo"] for m in kardex["movimientos"]["registros"]]


def saldo(cantidad, costo, valor):
    return {"cantidad": cantidad, "costo_promedio": costo, "valor": valor}


def total(cantidad, valor):
    return {"cantidad": cantidad, "valor": valor}


def test_filtra_por_rango_sin_recalcular_saldos(client):
    """CA-1 · RN-2, RN-5"""
    arroz = ejemplo(client)
    completo = filtrar(client, arroz)["movimientos"]["registros"]

    kardex = filtrar(client, arroz, desde="2026-12-01", hasta="2026-12-31")

    assert kardex["movimientos"]["registros"] == completo[2:]
    assert kardex["movimientos"]["total"] == 2


def test_resumen_del_periodo(client):
    """CA-2 · RN-6"""
    arroz = ejemplo(client)

    periodo = filtrar(client, arroz, desde="2026-12-01", hasta="2026-12-31")["periodo"]

    assert periodo == {
        "saldo_inicial": saldo(15, "3.50", "52.50"),
        "entradas": total(10, "41.00"),
        "salidas": total(6, "22.44"),
        "saldo_final": saldo(19, "3.74", "71.06"),
        "fuera_de_orden": False,
    }


def test_solo_desde_o_solo_hasta(client):
    """CA-3 · RN-2"""
    arroz = ejemplo(client)

    assert codigos(filtrar(client, arroz, desde="2026-12-01")) == ["E-0002", "S-0002"]

    hasta = filtrar(client, arroz, hasta="2026-11-30")
    assert codigos(hasta) == ["E-0001", "S-0001"]
    assert hasta["periodo"]["saldo_inicial"] == saldo(0, "0.00", "0.00")
    assert hasta["periodo"]["saldo_final"] == saldo(15, "3.50", "52.50")
    assert hasta["periodo"]["entradas"] == total(20, "70.00")
    assert hasta["periodo"]["salidas"] == total(5, "17.50")


def test_rango_sin_movimientos(client):
    """CA-4 · RN-6"""
    arroz = ejemplo(client)

    kardex = filtrar(client, arroz, desde="2026-11-26", hasta="2026-12-04")

    assert codigos(kardex) == []
    assert kardex["periodo"] == {
        "saldo_inicial": saldo(15, "3.50", "52.50"),
        "entradas": total(0, "0.00"),
        "salidas": total(0, "0.00"),
        "saldo_final": saldo(15, "3.50", "52.50"),
        "fuera_de_orden": False,
    }


def test_rango_sin_movimientos_y_sin_desde_empieza_en_cero(client):
    """RN-6"""
    arroz = ejemplo(client)

    periodo = filtrar(client, arroz, hasta="2026-11-01")["periodo"]

    assert periodo["saldo_inicial"] == periodo["saldo_final"] == saldo(0, "0.00", "0.00")


def test_filtra_por_tipo_sin_cambiar_saldos(client):
    """CA-7 · RN-5, RN-7"""
    arroz = ejemplo(client)
    completo = filtrar(client, arroz)["movimientos"]["registros"]

    entradas = filtrar(client, arroz, tipo="entrada")["movimientos"]["registros"]
    salidas = filtrar(client, arroz, tipo="salida")["movimientos"]["registros"]

    assert entradas == [completo[0], completo[2]]
    assert salidas == [completo[1], completo[3]]


def test_el_tipo_no_cambia_el_resumen(client):
    """CA-8 · RN-7"""
    arroz = ejemplo(client)
    diciembre = {"desde": "2026-12-01", "hasta": "2026-12-31"}

    solo_salidas = filtrar(client, arroz, tipo="salida", **diciembre)

    assert codigos(solo_salidas) == ["S-0002"]
    assert solo_salidas["periodo"] == filtrar(client, arroz, **diciembre)["periodo"]


def test_lista_filtrada_paginada_con_el_mismo_resumen(app, client):
    """CA-9 · RN-8"""
    [producto] = insertar_productos(app, ["Arroz"])
    insertar_movimientos(app, producto, 25)
    rango = {"desde": DIA.isoformat(), "hasta": DIA.isoformat()}

    pagina_1 = filtrar(client, producto, **rango)
    pagina_2 = filtrar(client, producto, pagina=2, **rango)

    assert pagina_1["movimientos"]["paginas"] == 2
    assert len(pagina_1["movimientos"]["registros"]) == 20
    assert len(pagina_2["movimientos"]["registros"]) == 5
    assert pagina_1["periodo"] == pagina_2["periodo"]
    assert pagina_1["periodo"]["entradas"] == total(25, "25.00")


def test_sin_fechas_no_hay_resumen(client):
    """CA-11 · RN-11"""
    arroz = ejemplo(client)

    assert filtrar(client, arroz)["periodo"] is None
    assert filtrar(client, arroz, tipo="entrada")["periodo"] is None
    assert filtrar(client, arroz, desde="", hasta="", tipo="")["periodo"] is None


def test_mantiene_el_saldo_actual_con_filtros(client):
    """CA-12 · RN-9"""
    arroz = ejemplo(client)

    producto = filtrar(client, arroz, desde="2026-11-01", hasta="2026-11-30")["producto"]

    assert (producto["stock"], producto["valor"]) == (19, "71.06")


@pytest.mark.parametrize(
    "params,campo,mensaje",
    [
        ({"desde": "2026-13-01"}, "desde", "Fecha inválida (AAAA-MM-DD)"),
        ({"hasta": "ayer"}, "hasta", "Fecha inválida (AAAA-MM-DD)"),
        (
            {"desde": "2026-12-10", "hasta": "2026-12-01"},
            "desde",
            "La fecha Desde no puede ser posterior a Hasta",
        ),
        ({"tipo": "ajuste"}, "tipo", "Valor no permitido"),
    ],
)
def test_rechaza_filtros_invalidos(client, params, campo, mensaje):
    """CA-5, CA-13 · RN-3"""
    arroz = crear_producto(client)

    r = client.get(f"/api/kardex/{arroz['id']}", query_string=params)

    assert r.status_code == 400
    assert error(r)["codigo"] == "VALIDACION"
    assert error(r)["detalle"]["campos"] == {campo: mensaje}


def test_avisa_movimientos_fuera_de_orden_de_fecha(client):
    """CA-14 · RN-12"""
    arroz = ejemplo(client)
    entrada(client, arroz, 5, "3.50", fecha_compra="2026-11-20")  # movimiento 5

    noviembre = filtrar(client, arroz, desde="2026-11-01", hasta="2026-11-30")
    diciembre = filtrar(client, arroz, desde="2026-12-01", hasta="2026-12-31")

    assert codigos(noviembre) == ["E-0001", "S-0001", "E-0003"]
    assert noviembre["periodo"]["fuera_de_orden"] is True
    assert diciembre["periodo"]["fuera_de_orden"] is False


def test_avisa_si_otro_movimiento_quedo_entre_los_del_rango(client):
    """RN-12, caso (a): ninguno del rango está fuera de orden, pero otro quedó en medio."""
    arroz = crear_producto(client)
    entrada(client, arroz["id"], 10, "5.00", fecha_compra="2026-12-01")
    entrada(client, arroz["id"], 10, "5.00", fecha_compra="2026-12-10")
    entrada(client, arroz["id"], 10, "5.00", fecha_compra="2026-12-02")

    periodo = filtrar(client, arroz["id"], desde="2026-12-01", hasta="2026-12-02")["periodo"]

    assert periodo["fuera_de_orden"] is True


def test_sin_fechas_fuera_de_orden_no_avisa(client):
    """RN-12"""
    arroz = ejemplo(client)

    periodo = filtrar(client, arroz, desde="2026-11-01", hasta="2026-11-30")["periodo"]

    assert periodo["fuera_de_orden"] is False
