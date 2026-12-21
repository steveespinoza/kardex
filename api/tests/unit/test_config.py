import pytest

from app.config import _origenes, _url_bd


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("", []),
        ("https://kardex.vercel.app", ["https://kardex.vercel.app"]),
        ("https://kardex.vercel.app/", ["https://kardex.vercel.app"]),
        (
            " https://kardex.vercel.app/ , http://localhost:5173 ,",
            ["https://kardex.vercel.app", "http://localhost:5173"],
        ),
    ],
)
def test_origenes_de_cors(valor, esperado):
    assert _origenes(valor) == esperado


@pytest.mark.parametrize("prefijo", ["postgresql://", "postgres://"])
def test_url_bd_usa_psycopg(monkeypatch, prefijo):
    monkeypatch.setenv("URL_PRUEBA", f"{prefijo}u:c@host/db?sslmode=require")
    assert _url_bd("URL_PRUEBA") == "postgresql+psycopg://u:c@host/db?sslmode=require"


def test_cors_permite_solo_el_origen_configurado():
    from app import create_app
    from app.config import Config

    class ConfigCors(Config):
        SQLALCHEMY_DATABASE_URI = "postgresql+psycopg://u:c@localhost/db"
        CORS_ORIGINS = _origenes("https://kardex.vercel.app/")

    cliente = create_app(ConfigCors).test_client()
    cabeceras = {"Access-Control-Request-Method": "POST"}

    permitido = cliente.options(
        "/api/salidas", headers={**cabeceras, "Origin": "https://kardex.vercel.app"}
    )
    assert permitido.headers["Access-Control-Allow-Origin"] == "https://kardex.vercel.app"

    ajeno = cliente.options("/api/salidas", headers={**cabeceras, "Origin": "https://otro.com"})
    assert "Access-Control-Allow-Origin" not in ajeno.headers
