"""Política de cálculo y redondeo del promedio ponderado (plan 001)."""

from decimal import Decimal as D

import pytest

from app.errors import StockInsuficiente
from app.services.inventario import SALDO_INICIAL, Saldo, calcular_entrada, calcular_salida


def test_primera_entrada_fija_el_promedio_igual_al_costo():
    r = calcular_entrada(SALDO_INICIAL, 10, D("5.00"))
    assert r.costo_unitario == D("5.00")
    assert r.costo_total == D("50.00")
    assert r.saldo == Saldo(10, D("50.00"), D("5.000000"))


def test_segunda_entrada_recalcula_el_promedio_ponderado():
    r = calcular_entrada(Saldo(10, D("50.00"), D("5.000000")), 10, D("6.00"))
    assert r.costo_total == D("60.00")
    assert r.saldo == Saldo(20, D("110.00"), D("5.500000"))


def test_salida_se_valoriza_al_promedio_y_no_lo_cambia():
    r = calcular_salida(Saldo(20, D("110.00"), D("5.500000")), 5)
    assert r.costo_unitario == D("5.500000")
    assert r.costo_total == D("27.50")
    assert r.saldo == Saldo(15, D("82.50"), D("5.500000"))


def test_promedio_con_decimales_periodicos_se_guarda_con_seis_decimales():
    r = calcular_entrada(SALDO_INICIAL, 3, D("3.33"))
    r = calcular_entrada(r.saldo, 1, D("3.34"))
    assert r.saldo == Saldo(4, D("13.33"), D("3.332500"))


def test_costo_de_salida_se_redondea_al_centimo_hacia_arriba_en_la_mitad():
    saldo = Saldo(3, D("10.00"), D("3.333333"))
    r = calcular_salida(saldo, 1)
    assert r.costo_total == D("3.33")
    assert r.saldo == Saldo(2, D("6.67"), D("3.333333"))

    r = calcular_salida(Saldo(4, D("10.02"), D("2.505000")), 1)
    assert r.costo_total == D("2.51")  # 2.505 → 2.51 (ROUND_HALF_UP)


def test_salida_que_vacia_el_stock_absorbe_el_residuo_de_centimos():
    saldo = Saldo(3, D("10.00"), D("3.333333"))
    for _ in range(2):
        saldo = calcular_salida(saldo, 1).saldo
    assert saldo == Saldo(1, D("3.34"), D("3.333333"))

    r = calcular_salida(saldo, 1)
    assert r.costo_total == D("3.34")
    assert r.saldo.cantidad == 0
    assert r.saldo.valor == D("0.00")


def test_salida_total_deja_saldo_cero():
    r = calcular_salida(Saldo(15, D("82.50"), D("5.500000")), 15)
    assert r.costo_total == D("82.50")
    assert (r.saldo.cantidad, r.saldo.valor) == (0, D("0.00"))


def test_salida_mayor_al_stock_se_rechaza_indicando_el_disponible():
    with pytest.raises(StockInsuficiente) as exc:
        calcular_salida(Saldo(15, D("82.50"), D("5.500000")), 16)
    assert exc.value.detalle == {"stock_disponible": 15}


def test_salida_sin_stock_se_rechaza():
    with pytest.raises(StockInsuficiente):
        calcular_salida(SALDO_INICIAL, 1)
