from tests.integracion.ayudas import crear_producto, entrada, error, movimientos, salida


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
