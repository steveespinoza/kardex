import pytest

from app.services.codigos import formatear_codigo, siguiente_codigo


@pytest.mark.parametrize(
    ("prefijo", "numero", "esperado"),
    [
        ("P", 1, "P-0001"),
        ("E", 42, "E-0042"),
        ("S", 9999, "S-9999"),
        ("P", 10000, "P-10000"),
    ],
)
def test_formatea_con_cuatro_digitos_sin_truncar(prefijo, numero, esperado):
    assert formatear_codigo(prefijo, numero) == esperado


def test_prefijo_desconocido_no_se_acepta():
    with pytest.raises(KeyError):
        siguiente_codigo(None, "X")
