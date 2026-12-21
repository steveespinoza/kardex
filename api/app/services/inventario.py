"""Reglas de negocio del inventario: promedio ponderado y validación de stock.

Este es el único lugar del sistema donde se calculan saldos (constitución, principio 3).

Política de cálculo y redondeo (plan 001):
- El valor del saldo, al céntimo, es el dato maestro; el promedio se deriva con 6 decimales.
- Entrada: costo_total = cantidad × costo; valor += costo_total; promedio = valor / cantidad.
- Salida: costo_total = cantidad × promedio redondeado al céntimo; el promedio no cambia.
- Salida que vacía el stock: su costo es todo el valor restante (absorbe residuos de céntimos).

Cada entrada o salida se registra en una transacción que bloquea la fila del producto
(SELECT … FOR UPDATE): dos operaciones simultáneas sobre el mismo producto se atienden en fila
y la segunda ve el saldo que dejó la primera.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.errors import (
    CategoriaNoEncontrada,
    NombreDuplicado,
    ProductoNoEncontrado,
    ProductoRepetido,
    StockInsuficiente,
)
from app.extensions import db
from app.models import Categoria, Entrada, Movimiento, Producto, Salida
from app.services.codigos import siguiente_codigo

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


# --- Cálculo (sin base de datos) -----------------------------------------------------------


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


# --- Operaciones contra la base de datos ---------------------------------------------------


@contextmanager
def _transaccion() -> Iterator[None]:
    """Confirma todo al final o revierte todo ante cualquier error (también libera el bloqueo)."""
    try:
        yield
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def saldo_desde_movimiento(movimiento: Movimiento | None) -> Saldo:
    if movimiento is None:
        return SALDO_INICIAL
    return Saldo(movimiento.saldo_cantidad, movimiento.saldo_valor, movimiento.saldo_costo_prom)


def saldo_actual(producto_id: int) -> Saldo:
    """El saldo de un producto es el que dejó su último movimiento registrado (RN-2, RN-13)."""
    ultimo = db.session.scalars(
        select(Movimiento)
        .where(Movimiento.producto_id == producto_id)
        .order_by(Movimiento.id.desc())
        .limit(1)
    ).first()
    return saldo_desde_movimiento(ultimo)


def _bloquear_producto(producto_id: int) -> Producto:
    producto = db.session.scalars(
        select(Producto).where(Producto.id == producto_id).with_for_update(of=Producto)
    ).first()
    if producto is None:
        raise ProductoNoEncontrado(producto_id)
    return producto


def _nombre_ocupado(nombre: str) -> bool:
    consulta = select(Producto.id).where(func.lower(Producto.nombre) == nombre.lower())
    return db.session.scalars(consulta).first() is not None


def crear_producto(nombre: str, categoria_id: int, unidad: str) -> Producto:
    if db.session.get(Categoria, categoria_id) is None:
        raise CategoriaNoEncontrada(categoria_id)
    # Se verifica antes de pedir el código para no gastar números de la secuencia (RN-1).
    if _nombre_ocupado(nombre):
        raise NombreDuplicado(nombre)
    try:
        with _transaccion():
            producto = Producto(
                codigo=siguiente_codigo(db.session, "P"),
                nombre=nombre,
                categoria_id=categoria_id,
                unidad=unidad,
            )
            db.session.add(producto)
    except IntegrityError as exc:
        # Dos altas simultáneas con el mismo nombre: el índice único decide (RN-15).
        if "ux_producto_nombre" in str(exc.orig):
            raise NombreDuplicado(nombre) from exc
        raise
    return producto


@dataclass(frozen=True)
class LineaEntrada:
    """Producto, cantidad y costo de una línea de factura."""

    producto_id: int
    cantidad: int
    costo_unitario: Decimal


def _agregar_entrada(
    producto: Producto, proveedor: str, nro_factura: str, fecha_compra: date, linea: LineaEntrada
) -> Entrada:
    """Calcula el nuevo saldo y agrega la entrada con su movimiento (sin confirmar)."""
    resultado = calcular_entrada(saldo_actual(producto.id), linea.cantidad, linea.costo_unitario)
    codigo = siguiente_codigo(db.session, "E")
    entrada = Entrada(
        codigo=codigo,
        producto=producto,
        proveedor=proveedor,
        nro_factura=nro_factura,
        fecha_compra=fecha_compra,
        cantidad=linea.cantidad,
        costo_unitario=linea.costo_unitario,
    )
    db.session.add(entrada)
    db.session.add(_movimiento(producto.id, "E", codigo, fecha_compra, linea.cantidad, resultado))
    db.session.flush()
    return entrada


def registrar_entrada(
    producto_id: int,
    proveedor: str,
    nro_factura: str,
    fecha_compra: date,
    cantidad: int,
    costo_unitario: Decimal,
) -> Entrada:
    with _transaccion():
        producto = _bloquear_producto(producto_id)
        entrada = _agregar_entrada(
            producto,
            proveedor,
            nro_factura,
            fecha_compra,
            LineaEntrada(producto_id, cantidad, costo_unitario),
        )
    return entrada


def _repetidos(lineas: list[LineaEntrada]) -> list[str]:
    vistos: set[int] = set()
    campos = []
    for indice, linea in enumerate(lineas):
        if linea.producto_id in vistos:
            campos.append(f"lineas.{indice}.producto_id")
        vistos.add(linea.producto_id)
    return campos


def registrar_factura(
    proveedor: str, nro_factura: str, fecha_compra: date, lineas: list[LineaEntrada]
) -> list[Entrada]:
    """Registra una entrada por línea, todas o ninguna (spec 002, RN-5 a RN-7).

    Los productos se bloquean en orden de id para que dos facturas simultáneas con productos
    en común no se esperen mutuamente; las líneas se aplican en el orden recibido.
    """
    repetidos = _repetidos(lineas)
    if repetidos:
        raise ProductoRepetido(repetidos)
    indice_de = {linea.producto_id: i for i, linea in enumerate(lineas)}
    with _transaccion():
        productos = {}
        for producto_id in sorted(indice_de):
            try:
                productos[producto_id] = _bloquear_producto(producto_id)
            except ProductoNoEncontrado:
                campo = f"lineas.{indice_de[producto_id]}.producto_id"
                raise ProductoNoEncontrado(producto_id, campo) from None
        entradas = [
            _agregar_entrada(productos[ln.producto_id], proveedor, nro_factura, fecha_compra, ln)
            for ln in lineas
        ]
    return entradas


def registrar_salida(
    producto_id: int, fecha_salida: date, cantidad: int
) -> tuple[Salida, Movimiento]:
    with _transaccion():
        producto = _bloquear_producto(producto_id)
        resultado = calcular_salida(saldo_actual(producto.id), cantidad)  # RN-10
        codigo = siguiente_codigo(db.session, "S")
        salida = Salida(
            codigo=codigo, producto=producto, fecha_salida=fecha_salida, cantidad=cantidad
        )
        movimiento = _movimiento(producto.id, "S", codigo, fecha_salida, cantidad, resultado)
        db.session.add_all([salida, movimiento])
    return salida, movimiento


def _movimiento(
    producto_id: int, tipo: str, codigo: str, fecha: date, cantidad: int, r: ResultadoMovimiento
) -> Movimiento:
    return Movimiento(
        producto_id=producto_id,
        tipo=tipo,
        ref_codigo=codigo,
        fecha=fecha,
        cantidad=cantidad,
        costo_unitario=r.costo_unitario,
        costo_total=r.costo_total,
        saldo_cantidad=r.saldo.cantidad,
        saldo_valor=r.saldo.valor,
        saldo_costo_prom=r.saldo.costo_promedio,
    )
