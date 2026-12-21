"""Validación de entrada sin base de datos (los mensajes de error que verá el usuario)."""

import pytest
from pydantic import ValidationError

from app import create_app
from app.config import TestConfig
from app.errors import errores_de_validacion
from app.schemas import (
    FacturaNueva,
    LineaFactura,
    ParametrosLista,
    ParametrosProductos,
    ProductoNuevo,
    SalidaNueva,
)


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


LINEA = {"producto_id": 1, "cantidad": 10, "costo_unitario": "5.00"}
FACTURA = {
    "proveedor": "Distribuidora Sur",
    "nro_factura": "F001-123",
    "fecha_compra": "2026-12-20",
    "lineas": [LINEA],
}


def test_factura_valida():
    f = FacturaNueva.model_validate({**FACTURA, "proveedor": "  Distribuidora Sur  "})
    assert f.proveedor == "Distribuidora Sur"
    assert str(f.lineas[0].costo_unitario) == "5.00"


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
    assert campos(LineaFactura, {**LINEA, "cantidad": cantidad})["cantidad"] == mensaje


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
    resultado = campos(LineaFactura, {**LINEA, "costo_unitario": costo})
    assert resultado["costo_unitario"] == mensaje


def test_fecha_futura_rechazada():
    resultado = campos(SalidaNueva, {"producto_id": 1, "fecha_salida": "2026-12-21", "cantidad": 1})
    assert resultado["fecha_salida"] == "La fecha no puede ser posterior a hoy"


def test_campos_del_servidor_rechazados():
    resultado = campos(LineaFactura, {**LINEA, "unidad": "kg", "subtotal": "50.00"})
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


# --- Parámetros de las listas paginadas (spec 005) ----------------------------------------


def test_pagina_por_defecto_y_desde_la_url():
    assert ParametrosLista.model_validate({}).pagina == 1
    assert ParametrosLista.model_validate({"pagina": "3"}).pagina == 3


@pytest.mark.parametrize(
    "pagina,mensaje",
    [
        ("0", "Debe ser mayor que 0"),
        ("-1", "Debe ser mayor que 0"),
        ("a", "Debe ser un número entero"),
        ("1.5", "Debe ser un número entero"),
    ],
)
def test_pagina_invalida(pagina, mensaje):
    assert campos(ParametrosLista, {"pagina": pagina}) == {"pagina": mensaje}


def test_parametros_desconocidos_se_ignoran():
    assert ParametrosLista.model_validate({"pagina": "2", "otro": "x"}).pagina == 2


def test_busqueda_sin_espacios_extremos_y_opcional():
    assert ParametrosProductos.model_validate({}).q is None
    assert ParametrosProductos.model_validate({"q": "  azu  "}).q == "azu"
    assert ParametrosProductos.model_validate({"q": "   "}).q is None


def test_busqueda_demasiado_larga():
    assert campos(ParametrosProductos, {"q": "a" * 121}) == {"q": "Máximo 120 caracteres"}
