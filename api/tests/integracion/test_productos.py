import pytest

from tests.integracion.ayudas import crear_producto, entrada, error, salida


def test_crea_con_codigo_consecutivo_y_saldo_cero(client):
    """CA-1, CA-2 · RN-1, RN-2"""
    arroz = crear_producto(client, "Arroz", "Abarrotes", "kg")
    assert arroz["codigo"] == "P-0001"
    assert (arroz["nombre"], arroz["categoria"], arroz["unidad"]) == ("Arroz", "Abarrotes", "kg")
    assert (arroz["stock"], arroz["costo_promedio"], arroz["valor"]) == (0, "0.00", "0.00")

    azucar = crear_producto(client, "Azúcar", "Abarrotes", "kg")
    assert azucar["codigo"] == "P-0002"


@pytest.mark.parametrize("campo", ["nombre", "categoria", "unidad"])
def test_rechaza_campos_vacios(client, campo):
    """CA-3"""
    datos = {"nombre": "Arroz", "categoria": "Abarrotes", "unidad": "kg", campo: "   "}
    r = client.post("/api/productos", json=datos)
    assert r.status_code == 400
    assert campo in error(r)["detalle"]["campos"]


def test_rechaza_campo_faltante(client):
    """CA-3"""
    r = client.post("/api/productos", json={"nombre": "Arroz", "categoria": "Abarrotes"})
    assert r.status_code == 400
    assert "unidad" in error(r)["detalle"]["campos"]


def test_rechaza_nombre_repetido_sin_mayusculas_ni_espacios(client):
    """CA-17 · RN-15"""
    crear_producto(client, "Arroz")
    r = client.post(
        "/api/productos", json={"nombre": " arroz ", "categoria": "Otra", "unidad": "und"}
    )
    assert r.status_code == 409
    assert error(r)["codigo"] == "NOMBRE_DUPLICADO"
    assert "nombre" in error(r)["detalle"]["campos"]


def test_guarda_el_nombre_sin_espacios_extremos(client):
    assert crear_producto(client, "  Fideos  ")["nombre"] == "Fideos"


def test_no_acepta_codigo_enviado_por_el_cliente(client):
    """RN-1"""
    r = client.post(
        "/api/productos",
        json={"codigo": "P-9999", "nombre": "Arroz", "categoria": "Abarrotes", "unidad": "kg"},
    )
    assert r.status_code == 400
    assert "codigo" in error(r)["detalle"]["campos"]


def test_lista_con_saldos_actuales(client):
    """CA-15"""
    arroz = crear_producto(client, "Arroz")
    azucar = crear_producto(client, "Azúcar")
    crear_producto(client, "Fideos")
    entrada(client, arroz["id"], 10, "5.00")
    entrada(client, arroz["id"], 10, "6.00")
    salida(client, arroz["id"], 5)
    entrada(client, azucar["id"], 4, "3.25")

    lista = client.get("/api/productos").get_json()
    resumen = {p["nombre"]: (p["stock"], p["costo_promedio"], p["valor"]) for p in lista}
    assert resumen == {
        "Arroz": (15, "5.50", "82.50"),
        "Azúcar": (4, "3.25", "13.00"),
        "Fideos": (0, "0.00", "0.00"),
    }
    assert [p["codigo"] for p in lista] == ["P-0001", "P-0002", "P-0003"]


def test_lista_en_orden_alfabetico_sin_mayusculas_ni_tildes(client):
    """CA-21"""
    for nombre in ["zeta", "Azúcar", "arroz", "Ácido"]:
        crear_producto(client, nombre)

    lista = client.get("/api/productos").get_json()
    assert [p["nombre"] for p in lista] == ["Ácido", "arroz", "Azúcar", "zeta"]
