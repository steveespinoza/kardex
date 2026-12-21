"""Reglas de negocio del inventario: promedio ponderado y validación de stock.

Este es el único lugar del sistema donde se calculan saldos (constitución, principio 3).

Política de cálculo y redondeo (plan 001):
- El valor del saldo, al céntimo, es el dato maestro; el promedio se deriva con 6 decimales.
- Entrada: costo_total = cantidad × costo; valor += costo_total; promedio = valor / cantidad.
- Salida: costo_total = cantidad × promedio redondeado al céntimo; el promedio no cambia.
- Salida que vacía el stock: su costo es todo el valor restante (absorbe residuos de céntimos).
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.errors import StockInsuficiente

CENTIMO = Decimal("0.01")
SEIS_DECIMALES = Decimal("0.000001")


def a_centimos(monto: Decimal) -> Decimal:
    return monto.quantize(CENTIMO, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Saldo:
    cantidad: int
    valor: Decimal
    costo_promedio: Decimal


SALDO_INICIAL = Saldo(0, Decimal("0.00"), Decimal("0.000000"))


@dataclass(frozen=True)
class ResultadoMovimiento:
    costo_unitario: Decimal
    costo_total: Decimal
    saldo: Saldo


def calcular_entrada(saldo: Saldo, cantidad: int, costo_unitario: Decimal) -> ResultadoMovimiento:
    costo_total = a_centimos(cantidad * costo_unitario)
    nueva_cantidad = saldo.cantidad + cantidad
    nuevo_valor = saldo.valor + costo_total
    promedio = (nuevo_valor / nueva_cantidad).quantize(SEIS_DECIMALES, rounding=ROUND_HALF_UP)
    return ResultadoMovimiento(
        costo_unitario=costo_unitario,
        costo_total=costo_total,
        saldo=Saldo(nueva_cantidad, nuevo_valor, promedio),
    )


def calcular_salida(saldo: Saldo, cantidad: int) -> ResultadoMovimiento:
    if cantidad > saldo.cantidad:
        raise StockInsuficiente(solicitado=cantidad, disponible=saldo.cantidad)

    nueva_cantidad = saldo.cantidad - cantidad
    if nueva_cantidad == 0:
        costo_total = saldo.valor
    else:
        costo_total = a_centimos(cantidad * saldo.costo_promedio)
    return ResultadoMovimiento(
        costo_unitario=saldo.costo_promedio,
        costo_total=costo_total,
        saldo=Saldo(nueva_cantidad, saldo.valor - costo_total, saldo.costo_promedio),
    )
