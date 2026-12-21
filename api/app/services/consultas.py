"""Consultas de solo lectura: listas paginadas, kardex y resumen del inventario."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, func, or_, select, true
from sqlalchemy.orm import joinedload

from app.errors import ProductoNoEncontrado
from app.extensions import db
from app.models import Categoria, Entrada, Movimiento, Producto, Salida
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


def _contiene(columna, q: str):
    """El texto aparece en la columna, sin mayúsculas ni tildes (spec 005, RN-9).

    Se usa strpos y no LIKE para que % y _ se busquen como texto.
    """
    return func.strpos(func.normalizar(columna), func.normalizar(q)) > 0


def _coincide(q: str):
    """El texto aparece en el nombre o en el código del producto."""
    return or_(_contiene(Producto.nombre, q), _contiene(Producto.codigo, q))


def _productos_con_saldo() -> Select:
    """Productos en orden alfabético con su último movimiento (su saldo actual)."""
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
    return consulta


def listar_productos(pagina: int = 1, q: str | None = None) -> Pagina:
    """Productos en orden alfabético con su saldo actual (último movimiento por producto)."""
    consulta = _productos_con_saldo()
    if q:
        consulta = consulta.where(_coincide(q))
    filas, total = _paginar(consulta, pagina)
    registros = [(producto, saldo_desde_movimiento(mov)) for producto, mov in filas]
    return Pagina(registros, pagina, total)


def listar_salidas(
    pagina: int = 1, desde: date | None = None, hasta: date | None = None
) -> Pagina:
    """Salidas de la más reciente a la más antigua, con el movimiento que fija su costo.

    `desde` y `hasta` (incluidos) filtran por fecha de salida (spec 006, RN-10).
    """
    consulta = (
        select(Salida, Movimiento)
        .join(Movimiento, Movimiento.ref_codigo == Salida.codigo)
        .options(joinedload(Salida.producto))
        .order_by(Salida.id.desc())
    )
    if desde:
        consulta = consulta.where(Salida.fecha_salida >= desde)
    if hasta:
        consulta = consulta.where(Salida.fecha_salida <= hasta)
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


def buscar_entradas(
    pagina: int = 1,
    proveedor: str | None = None,
    nro_factura: str | None = None,
    desde: date | None = None,
    hasta: date | None = None,
) -> Pagina:
    """Entradas de la más reciente a la más antigua, filtradas por proveedor, n.º de factura
    (sin mayúsculas ni tildes) o fecha de compra (spec 006, RN-10)."""
    consulta = select(Entrada).options(joinedload(Entrada.producto)).order_by(Entrada.id.desc())
    if proveedor:
        consulta = consulta.where(_contiene(Entrada.proveedor, proveedor))
    if nro_factura:
        consulta = consulta.where(_contiene(Entrada.nro_factura, nro_factura))
    if desde:
        consulta = consulta.where(Entrada.fecha_compra >= desde)
    if hasta:
        consulta = consulta.where(Entrada.fecha_compra <= hasta)
    filas, total = _paginar(consulta, pagina)
    return Pagina([entrada for (entrada,) in filas], pagina, total)


@dataclass(frozen=True)
class ValorCategoria:
    categoria: str
    productos: int
    valor: Decimal


@dataclass(frozen=True)
class Resumen:
    productos: int
    valor_total: Decimal
    por_categoria: list[ValorCategoria]
    sin_stock: list[Producto]


def resumen_inventario() -> Resumen:
    """Totales del inventario con el saldo actual de cada producto (spec 006, RN-9, RN-10).

    Las categorías van en orden alfabético y solo aparecen las que tienen productos.
    """
    filas = db.session.execute(_productos_con_saldo()).all()
    saldos = [(producto, saldo_desde_movimiento(mov)) for producto, mov in filas]
    por_categoria = []
    for categoria in listar_categorias():
        valores = [s.valor for p, s in saldos if p.categoria_id == categoria.id]
        if valores:
            por_categoria.append(ValorCategoria(categoria.nombre, len(valores), sum(valores)))
    return Resumen(
        productos=len(saldos),
        valor_total=sum((s.valor for _, s in saldos), Decimal("0")),
        por_categoria=por_categoria,
        sin_stock=[p for p, s in saldos if s.cantidad == 0],
    )
