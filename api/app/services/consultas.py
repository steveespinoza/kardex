"""Consultas de solo lectura: listas paginadas, kardex y resumen del inventario."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, case, exists, func, or_, select, true
from sqlalchemy.orm import aliased, joinedload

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


def listar_salidas(pagina: int = 1, desde: date | None = None, hasta: date | None = None) -> Pagina:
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


# Tipo de movimiento en la API y en la tabla movimiento.
TIPOS = {"entrada": "E", "salida": "S"}


@dataclass(frozen=True)
class TotalPeriodo:
    cantidad: int
    valor: Decimal


@dataclass(frozen=True)
class Periodo:
    """Resumen de un rango de fechas del kardex (spec 007, RN-6 y RN-12)."""

    saldo_inicial: Saldo
    entradas: TotalPeriodo
    salidas: TotalPeriodo
    saldo_final: Saldo
    fuera_de_orden: bool


def _en_rango(desde: date | None, hasta: date | None) -> list[Any]:
    """Condiciones sobre la fecha del movimiento; un límite que falta no filtra (RN-2)."""
    condiciones = []
    if desde:
        condiciones.append(Movimiento.fecha >= desde)
    if hasta:
        condiciones.append(Movimiento.fecha <= hasta)
    return condiciones


def kardex(
    producto_id: int,
    pagina: int = 1,
    desde: date | None = None,
    hasta: date | None = None,
    tipo: str | None = None,
) -> tuple[Producto, Saldo, Pagina, Periodo | None]:
    """Producto con su saldo actual y una página de sus movimientos por orden de registro.

    El saldo no sale de la página que se ve, sino del último movimiento del producto (RN-7).
    Los filtros (spec 007) ocultan filas: cada movimiento conserva el saldo que tiene en el
    kardex completo (RN-5). Con alguna fecha se agrega el resumen del periodo, que no depende
    del tipo (RN-6, RN-7).
    """
    producto = db.session.get(Producto, producto_id)
    if producto is None:
        raise ProductoNoEncontrado(producto_id)
    consulta = (
        select(Movimiento)
        .where(Movimiento.producto_id == producto_id, *_en_rango(desde, hasta))
        .order_by(Movimiento.id)
    )
    if tipo:
        consulta = consulta.where(Movimiento.tipo == TIPOS[tipo])
    filas, total = _paginar(consulta, pagina)
    movimientos = [movimiento for (movimiento,) in filas]
    periodo = _periodo(producto_id, desde, hasta) if desde or hasta else None
    return producto, saldo_actual(producto_id), Pagina(movimientos, pagina, total), periodo


def _ultimo_movimiento(*condiciones) -> Movimiento | None:
    consulta = select(Movimiento).where(*condiciones).order_by(Movimiento.id.desc()).limit(1)
    return db.session.scalars(consulta).first()


def _suma(tipo: str, columna):
    return func.coalesce(func.sum(case((Movimiento.tipo == tipo, columna))), 0)


def _periodo(producto_id: int, desde: date | None, hasta: date | None) -> Periodo:
    """Saldo inicial, totales y saldo final de los movimientos con fecha en el rango (RN-6)."""
    del_producto = Movimiento.producto_id == producto_id
    en_rango = [del_producto, *_en_rango(desde, hasta)]
    primero, ultimo, cantidad, e_cant, e_valor, s_cant, s_valor = db.session.execute(
        select(
            func.min(Movimiento.id),
            func.max(Movimiento.id),
            func.count(),
            _suma("E", Movimiento.cantidad),
            _suma("E", Movimiento.costo_total),
            _suma("S", Movimiento.cantidad),
            _suma("S", Movimiento.costo_total),
        ).where(*en_rango)
    ).one()
    if primero is None:
        # Sin movimientos en el rango: el saldo vigente al empezar el rango (0 sin «Desde»).
        anterior = _ultimo_movimiento(del_producto, Movimiento.fecha < desde) if desde else None
        inicial = final = saldo_desde_movimiento(anterior)
        fuera_de_orden = False
    else:
        inicial = saldo_desde_movimiento(_ultimo_movimiento(del_producto, Movimiento.id < primero))
        final = saldo_desde_movimiento(db.session.get(Movimiento, ultimo))
        fuera_de_orden = _fuera_de_orden(del_producto, en_rango, primero, ultimo, cantidad)
    return Periodo(
        saldo_inicial=inicial,
        entradas=TotalPeriodo(int(e_cant), Decimal(e_valor)),
        salidas=TotalPeriodo(int(s_cant), Decimal(s_valor)),
        saldo_final=final,
        fuera_de_orden=fuera_de_orden,
    )


def _fuera_de_orden(del_producto, en_rango: list[Any], primero: int, ultimo: int, cantidad: int):
    """Hay fechas fuera de orden que pueden descuadrar el resumen (RN-12) si:

    a) otro movimiento del producto quedó registrado entre el primero y el último del rango, o
    b) algún movimiento del rango tiene fecha anterior a otro registrado antes que él.
    """
    entre = db.session.scalar(
        select(func.count()).where(del_producto, Movimiento.id.between(primero, ultimo))
    )
    if entre > cantidad:
        return True
    anterior = aliased(Movimiento)
    posterior_registrado_antes = exists().where(
        anterior.producto_id == Movimiento.producto_id,
        anterior.id < Movimiento.id,
        anterior.fecha > Movimiento.fecha,
    )
    consulta = select(Movimiento.id).where(*en_rango, posterior_registrado_antes).limit(1)
    return db.session.scalar(consulta) is not None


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
