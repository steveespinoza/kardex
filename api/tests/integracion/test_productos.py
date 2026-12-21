import pytest

from tests.integracion.ayudas import (
    crear_producto,
    datos_producto,
    entrada,
    error,
    registros,
    salida,
)
from tests.integracion.masivo import insertar_productos


def test_crea_con_codigo_consecutivo_y_saldo_cero(client):
    """CA-1, CA-2 · RN-1, RN-2"""
    arroz = crear_producto(client, "Arroz", "Abarrotes", "kg")
    assert arroz["codigo"] == "P-0001"
    assert (arroz["nombre"], arroz["categoria"], arroz["unidad"]) == ("Arroz", "Abarrotes", "kg")
    assert isinstance(arroz["categoria_id"], int)
    assert (arroz["stock"], arroz["costo_promedio"], arroz["valor"]) == (0, "0.00", "0.00")

    azucar = crear_producto(client, "Azúcar", "Abarrotes", "kg")
    assert azucar["codigo"] == "P-0002"


@pytest.mark.parametrize("campo", ["nombre", "categoria_id", "unidad"])
def test_rechaza_campos_vacios(client, campo):
    """CA-3"""
    datos = {**datos_producto(client), campo: "   "}
    r = client.post("/api/productos", json=datos)
    assert r.status_code == 400
    assert campo in error(r)["detalle"]["campos"]


def test_rechaza_campo_faltante(client):
    """CA-3"""
    datos = datos_producto(client)
    del datos["unidad"]
    r = client.post("/api/productos", json=datos)
    assert r.status_code == 400
    assert "unidad" in error(r)["detalle"]["campos"]


def test_rechaza_nombre_repetido_sin_mayusculas_ni_espacios(client):
    """CA-17 · RN-15"""
    crear_producto(client, "Arroz")
    r = client.post("/api/productos", json=datos_producto(client, " arroz ", "Otros", "unidad"))
    assert r.status_code == 409
    assert error(r)["codigo"] == "NOMBRE_DUPLICADO"
    assert "nombre" in error(r)["detalle"]["campos"]


def test_guarda_el_nombre_sin_espacios_extremos(client):
    assert crear_producto(client, "  Fideos  ")["nombre"] == "Fideos"


def test_no_acepta_codigo_enviado_por_el_cliente(client):
    """RN-1"""
    r = client.post("/api/productos", json={**datos_producto(client), "codigo": "P-9999"})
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

    lista = registros(client, "/api/productos")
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

    lista = registros(client, "/api/productos")
    assert [p["nombre"] for p in lista] == ["Ácido", "arroz", "Azúcar", "zeta"]


def test_crea_con_categoria_y_unidad_de_la_lista(client):
    """CA-4 · RN-2, RN-5"""
    leche = crear_producto(client, "Leche", "Lácteos", "litro")
    assert (leche["categoria"], leche["unidad"]) == ("Lácteos", "litro")
    listado = registros(client, "/api/productos")
    assert (listado[0]["categoria"], listado[0]["unidad"]) == ("Lácteos", "litro")


@pytest.mark.parametrize("unidad", ["kilo", "KG", "und"])
def test_rechaza_unidad_fuera_de_la_lista(client, unidad):
    """CA-5 · RN-2"""
    r = client.post("/api/productos", json=datos_producto(client, unidad=unidad))
    assert r.status_code == 400
    assert error(r)["detalle"]["campos"] == {"unidad": "Elige una unidad de la lista"}


def test_rechaza_categoria_inexistente_sin_gastar_codigo(client):
    """CA-6 · RN-5"""
    r = client.post("/api/productos", json={**datos_producto(client), "categoria_id": 999999})
    assert r.status_code == 400
    assert error(r)["codigo"] == "CATEGORIA_NO_ENCONTRADA"
    assert error(r)["detalle"]["campos"] == {"categoria_id": "Elige una categoría de la lista"}
    assert crear_producto(client)["codigo"] == "P-0001"


def test_rechaza_categoria_como_texto(client):
    """La categoría ya no es texto libre."""
    datos = {"nombre": "Arroz", "categoria": "Abarrotes", "unidad": "kg"}
    r = client.post("/api/productos", json=datos)
    assert r.status_code == 400
    assert set(error(r)["detalle"]["campos"]) == {"categoria", "categoria_id"}


# --- Búsqueda (spec 005, RN-9 y RN-10) ---------------------------------------------------


def buscar(client, q, **params):
    r = client.get("/api/productos", query_string={"q": q, **params})
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def nombres(cuerpo):
    return [p["nombre"] for p in cuerpo["registros"]]


@pytest.mark.parametrize("q", ["azu", "AZÚ", "  zúc  ", "ucar"])
def test_busca_por_nombre_sin_mayusculas_ni_tildes(app, client, q):
    """CA-12 · RN-9 (CA-2 y CA-3 de 003)"""
    insertar_productos(app, ["Arroz", "Azúcar", "Aceite"])
    assert nombres(buscar(client, q)) == ["Azúcar"]


def test_la_n_con_tilde_es_otra_letra(app, client):
    """RN-9: la ñ no se confunde con la n."""
    insertar_productos(app, ["Ñame", "Name", "Piña"])
    assert nombres(buscar(client, "ñam")) == ["Ñame"]
    assert nombres(buscar(client, "nam")) == ["Name"]
    assert nombres(buscar(client, "piñ")) == ["Piña"]


@pytest.mark.parametrize("q", ["0002", "p-0002", "P-0002"])
def test_busca_por_codigo(app, client, q):
    """CA-4 de 003"""
    insertar_productos(app, ["Arroz", "Azúcar", "Aceite"])
    assert nombres(buscar(client, q)) == ["Azúcar"]


def test_coincidencias_en_orden_alfabetico_con_saldo(app, client):
    """RN-9 (CA-6 de 003)"""
    insertar_productos(app, ["Galleta zeta", "Galleta ácida", "Galleta Beta", "Pan"])
    cuerpo = buscar(client, "galle")
    assert nombres(cuerpo) == ["Galleta ácida", "Galleta Beta", "Galleta zeta"]
    assert cuerpo["total"] == 3
    assert {"stock", "unidad", "codigo"} <= set(cuerpo["registros"][0])


def test_los_comodines_se_buscan_como_texto(app, client):
    insertar_productos(app, ["Alcohol 70%", "Alcohol puro", "Agua_mineral"])
    assert nombres(buscar(client, "70%")) == ["Alcohol 70%"]
    assert nombres(buscar(client, "%")) == ["Alcohol 70%"]
    assert nombres(buscar(client, "a_m")) == ["Agua_mineral"]


def test_mas_de_20_coincidencias_devuelve_20_y_el_total(app, client):
    """CA-13 · RN-10"""
    insertar_productos(app, [f"Galleta {n:02d}" for n in range(1, 26)] + ["Pan"])
    cuerpo = buscar(client, "galleta")
    assert len(cuerpo["registros"]) == 20
    assert (cuerpo["total"], cuerpo["paginas"]) == (25, 2)


def test_sin_coincidencias(app, client):
    insertar_productos(app, ["Arroz"])
    cuerpo = buscar(client, "xyz")
    assert (cuerpo["registros"], cuerpo["total"]) == ([], 0)


def test_busqueda_vacia_lista_todo(app, client):
    insertar_productos(app, ["Arroz", "Azúcar"])
    assert buscar(client, "   ")["total"] == 2


def test_rechaza_busqueda_demasiado_larga(client):
    r = client.get("/api/productos", query_string={"q": "a" * 121})
    assert r.status_code == 400
    assert error(r)["detalle"]["campos"] == {"q": "Máximo 120 caracteres"}
