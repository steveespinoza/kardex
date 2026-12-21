"""Consultas de solo lectura: listas y kardex."""

from sqlalchemy import select, true
from sqlalchemy.orm import joinedload

from app.errors import ProductoNoEncontrado
from app.extensions import db
from app.models import Categoria, Entrada, Movimiento, Producto, Salida
from app.services.inventario import Saldo, saldo_desde_movimiento

# Colación ICU: ordena sin distinguir mayúsculas ni tildes ("Ácido" antes que "arroz").
ORDEN_ALFABETICO = "und-x-icu"


def listar_categorias() -> list[Categoria]:
    """Categorías en orden alfabético, con el mismo criterio que los productos (RN-7)."""
    consulta = select(Categoria).order_by(Categoria.nombre.collate(ORDEN_ALFABETICO), Categoria.id)
    return list(db.session.scalars(consulta))


def listar_productos() -> list[tuple[Producto, Saldo]]:
    """Productos en orden alfabético con su saldo actual (último movimiento por producto)."""
    ultimo = (
        select(Movimiento)
        .where(Movimiento.producto_id == Producto.id)
        .order_by(Movimiento.id.desc())
        .limit(1)
        .lateral("ultimo")
    )
    ultimo_movimiento = db.aliased(Movimiento, ultimo)
    filas = db.session.execute(
        select(Producto, ultimo_movimiento)
        .outerjoin(ultimo_movimiento, true())
        .order_by(Producto.nombre.collate(ORDEN_ALFABETICO), Producto.id)
    ).all()
    return [(producto, saldo_desde_movimiento(mov)) for producto, mov in filas]


def listar_entradas() -> list[Entrada]:
    return list(
        db.session.scalars(
            select(Entrada).options(joinedload(Entrada.producto)).order_by(Entrada.id.desc())
        )
    )


def listar_salidas() -> list[tuple[Salida, Movimiento]]:
    filas = db.session.execute(
        select(Salida, Movimiento)
        .join(Movimiento, Movimiento.ref_codigo == Salida.codigo)
        .options(joinedload(Salida.producto))
        .order_by(Salida.id.desc())
    ).all()
    return [(salida, movimiento) for salida, movimiento in filas]


def kardex(producto_id: int) -> tuple[Producto, list[Movimiento]]:
    producto = db.session.get(Producto, producto_id)
    if producto is None:
        raise ProductoNoEncontrado(producto_id)
    movimientos = db.session.scalars(
        select(Movimiento).where(Movimiento.producto_id == producto_id).order_by(Movimiento.id)
    )
    return producto, list(movimientos)
