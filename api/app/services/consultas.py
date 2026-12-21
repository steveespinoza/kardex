"""Consultas de solo lectura: listas paginadas y kardex."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, func, or_, select, true
from sqlalchemy.orm import joinedload

from app.errors import ProductoNoEncontrado
from app.extensions import db
from app.models import Categoria, Movimiento, Producto, Salida
from app.services.inventario import Saldo, saldo_actual, saldo_desde_movimiento

# Colación ICU: ordena sin distinguir mayúsculas ni tildes ("Ácido" antes que "arroz").
ORDEN_ALFABETICO = "und-x-icu"

# Registros por página de cada lista (spec 005, RN-1).
POR_PAGINA = 20


@dataclass(frozen=True)
class Pagina:
    registros: list[Any]
    pagina: int
    total: int

    @property
    def paginas(self) -> int:
        """Número de páginas; una lista vacía tiene 1 (RN-4)."""
        return max(1, -(-self.total // POR_PAGINA))


def _paginar(consulta: Select, pagina: int) -> tuple[list[Any], int]:
    """Filas de la página pedida y total de la lista. Una página fuera de rango da [] (RN-8)."""
    total = db.session.scalar(select(func.count()).select_from(consulta.order_by(None).subquery()))
    filas = db.session.execute(consulta.offset((pagina - 1) * POR_PAGINA).limit(POR_PAGINA)).all()
    return list(filas), total


def listar_categorias() -> list[Categoria]:
    """Categorías en orden alfabético, con el mismo criterio que los productos (RN-7)."""
    consulta = select(Categoria).order_by(Categoria.nombre.collate(ORDEN_ALFABETICO), Categoria.id)
    return list(db.session.scalars(consulta))


def _coincide(q: str):
    """El texto aparece en el nombre o en el código, sin mayúsculas ni tildes (RN-9).

    Se usa strpos y no LIKE para que % y _ se busquen como texto.
    """
    buscado = func.normalizar(q)
    return or_(
        func.strpos(func.normalizar(Producto.nombre), buscado) > 0,
        func.strpos(func.normalizar(Producto.codigo), buscado) > 0,
    )


def listar_productos(pagina: int = 1, q: str | None = None) -> Pagina:
    """Productos en orden alfabético con su saldo actual (último movimiento por producto)."""
    ultimo = (
        select(Movimiento)
        .where(Movimiento.producto_id == Producto.id)
        .order_by(Movimiento.id.desc())
        .limit(1)
        .lateral("ultimo")
    )
    ultimo_movimiento = db.aliased(Movimiento, ultimo)
    consulta = (
        select(Producto, ultimo_movimiento)
        .outerjoin(ultimo_movimiento, true())
        .order_by(Producto.nombre.collate(ORDEN_ALFABETICO), Producto.id)
    )
    if q:
        consulta = consulta.where(_coincide(q))
    filas, total = _paginar(consulta, pagina)
    registros = [(producto, saldo_desde_movimiento(mov)) for producto, mov in filas]
    return Pagina(registros, pagina, total)


def listar_salidas(pagina: int = 1) -> Pagina:
    """Salidas de la más reciente a la más antigua, con el movimiento que fija su costo."""
    consulta = (
        select(Salida, Movimiento)
        .join(Movimiento, Movimiento.ref_codigo == Salida.codigo)
        .options(joinedload(Salida.producto))
        .order_by(Salida.id.desc())
    )
    filas, total = _paginar(consulta, pagina)
    return Pagina([(salida, movimiento) for salida, movimiento in filas], pagina, total)


def kardex(producto_id: int, pagina: int = 1) -> tuple[Producto, Saldo, Pagina]:
    """Producto con su saldo actual y una página de sus movimientos por orden de registro.

    El saldo no sale de la página que se ve, sino del último movimiento del producto (RN-7).
    """
    producto = db.session.get(Producto, producto_id)
    if producto is None:
        raise ProductoNoEncontrado(producto_id)
    consulta = (
        select(Movimiento).where(Movimiento.producto_id == producto_id).order_by(Movimiento.id)
    )
    filas, total = _paginar(consulta, pagina)
    movimientos = [movimiento for (movimiento,) in filas]
    return producto, saldo_actual(producto_id), Pagina(movimientos, pagina, total)
