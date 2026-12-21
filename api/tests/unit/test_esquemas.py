"""Validación de entrada sin base de datos (los mensajes de error que verá el usuario)."""

import pytest
from pydantic import ValidationError

from app import create_app
from app.config import TestConfig
from app.errors import errores_de_validacion
from app.schemas import EntradaNueva, FacturaNueva, LineaFactura, ProductoNuevo, SalidaNueva


class ConfigSinBase(TestConfig):
    SQLALCHEMY_DATABASE_URI = "postgresql+psycopg://sin:base@localhost/sin_base"


@pytest.fixture(autouse=True)
def contexto(hoy):
    with create_app(ConfigSinBase).app_context():
        yield


def campos(modelo, datos):
    with pytest.raises(ValidationError) as exc:
        modelo.model_validate(datos)
    return errores_de_validacion(exc.value)


ENTRADA = {
    "producto_id": 1,
    "proveedor": "Distribuidora Sur",
    "nro_factura": "F001-123",
    "fecha_compra": "2026-12-20",
    "cantidad": 10,
    "costo_unitario": "5.00",
}


def test_entrada_valida():
    e = EntradaNueva.model_validate({**ENTRADA, "proveedor": "  Distribuidora Sur  "})
    assert e.proveedor == "Distribuidora Sur"
    assert str(e.costo_unitario) == "5.00"


@pytest.mark.parametrize(
    "cantidad,mensaje",
    [
        (0, "Debe ser mayor que 0"),
        (-1, "Debe ser mayor que 0"),
        (2.5, "Debe ser un número entero"),
        ("3", "Debe ser un número entero"),
        (True, "Debe ser un número entero"),
        (None, "Debe ser un número entero"),
    ],
)
def test_cantidad_invalida(cantidad, mensaje):
    assert campos(EntradaNueva, {**ENTRADA, "cantidad": cantidad})["cantidad"] == mensaje


@pytest.mark.parametrize(
    "costo,mensaje",
    [
        ("0", "Debe ser mayor que 0"),
        ("-1", "Debe ser mayor que 0"),
        ("1.234", "Máximo 2 decimales"),
        ("abc", "Debe ser un número"),
    ],
)
def test_costo_invalido(costo, mensaje):
    resultado = campos(EntradaNueva, {**ENTRADA, "costo_unitario": costo})
    assert resultado["costo_unitario"] == mensaje


def test_fecha_futura_rechazada():
    resultado = campos(SalidaNueva, {"producto_id": 1, "fecha_salida": "2026-12-21", "cantidad": 1})
    assert resultado["fecha_salida"] == "La fecha no puede ser posterior a hoy"


def test_campos_del_servidor_rechazados():
    resultado = campos(EntradaNueva, {**ENTRADA, "unidad": "kg", "subtotal": "50.00"})
    assert resultado == {"unidad": "Campo no permitido", "subtotal": "Campo no permitido"}


def test_textos_vacios_y_faltantes():
    resultado = campos(ProductoNuevo, {"nombre": "  ", "categoria_id": "1"})
    assert resultado == {
        "nombre": "No puede estar vacío",
        "categoria_id": "Debe ser un número entero",
        "unidad": "Campo obligatorio",
    }


def test_unidad_solo_de_la_lista():
    resultado = campos(ProductoNuevo, {"nombre": "Arroz", "categoria_id": 1, "unidad": "kilo"})
    assert resultado == {"unidad": "Elige una unidad de la lista"}


LINEA = {"producto_id": 1, "cantidad": 10, "costo_unitario": "5.00"}


@pytest.mark.parametrize("cantidad", ["5", 5.0, True])
def test_linea_de_factura_exige_cantidad_entera_estricta(cantidad):
    assert "cantidad" in campos(LineaFactura, {**LINEA, "cantidad": cantidad})


def test_factura_ubica_el_error_en_la_linea():
    datos = {
        "proveedor": "Distribuidora Sur",
        "nro_factura": "F001-123",
        "fecha_compra": "2026-12-20",
        "lineas": [LINEA, {**LINEA, "costo_unitario": "1.234"}],
    }
    assert campos(FacturaNueva, datos) == {"lineas.1.costo_unitario": "Máximo 2 decimales"}
