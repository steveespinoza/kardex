"""Formato único de error también para solicitudes mal formadas."""

from tests.integracion.ayudas import error


def test_json_invalido(client):
    r = client.post("/api/productos", data="{no es json", content_type="application/json")
    assert r.status_code == 400
    assert error(r)["codigo"] == "SOLICITUD_INVALIDA"


def test_cuerpo_que_no_es_json(client):
    r = client.post("/api/productos", data="nombre=Arroz")
    assert r.status_code == 415
    assert error(r)["codigo"] == "SOLICITUD_INVALIDA"


def test_cuerpo_que_no_es_un_objeto(client):
    r = client.post("/api/productos", json=["Arroz"])
    assert r.status_code == 400
    assert error(r)["codigo"] == "VALIDACION"


def test_ruta_inexistente(client):
    r = client.get("/api/no-existe")
    assert r.status_code == 404
    assert error(r)["codigo"] == "NO_ENCONTRADO"


def test_metodo_no_permitido(client):
    r = client.delete("/api/productos")
    assert r.status_code == 405
    assert error(r)["codigo"] == "METODO_NO_PERMITIDO"
