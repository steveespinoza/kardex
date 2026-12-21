from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.catalogos import UNIDADES
from app.extensions import db


class Categoria(db.Model):
    """Categorías de producto. Solo se agregan por SQL (spec 004, RN-4)."""

    __tablename__ = "categoria"
    __table_args__ = (
        CheckConstraint(
            '(nombre COLLATE "C") = btrim(nombre COLLATE "C") AND nombre <> \'\'',
            name="ck_categoria_nombre",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Colación sin_tildes: el nombre es único sin distinguir mayúsculas ni tildes (RN-6).
    nombre: Mapped[str] = mapped_column(String(60, collation="sin_tildes"), unique=True)


class Producto(db.Model):
    __tablename__ = "producto"
    __table_args__ = (
        CheckConstraint(
            f"unidad IN ({', '.join(repr(u) for u in UNIDADES)})", name="ck_producto_unidad"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(12), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categoria.id", ondelete="RESTRICT"))
    unidad: Mapped[str] = mapped_column(String(20))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Join interno: la categoría es obligatoria. El FOR UPDATE de inventario bloquea solo producto.
    categoria: Mapped[Categoria] = relationship(lazy="joined", innerjoin=True)


# RN-15: nombre único sin distinguir mayúsculas (los espacios extremos se quitan al guardar).
Index("ux_producto_nombre", func.lower(Producto.nombre), unique=True)


class Entrada(db.Model):
    __tablename__ = "entrada"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="ck_entrada_cantidad"),
        CheckConstraint("costo_unitario > 0", name="ck_entrada_costo_unitario"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(12), unique=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    proveedor: Mapped[str] = mapped_column(String(120))
    nro_factura: Mapped[str] = mapped_column(String(30))  # RN-16: puede repetirse
    fecha_compra: Mapped[date] = mapped_column(Date)
    cantidad: Mapped[int] = mapped_column(Integer)
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    producto: Mapped[Producto] = relationship()


class Salida(db.Model):
    __tablename__ = "salida"
    __table_args__ = (CheckConstraint("cantidad > 0", name="ck_salida_cantidad"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(12), unique=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    fecha_salida: Mapped[date] = mapped_column(Date)
    cantidad: Mapped[int] = mapped_column(Integer)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    producto: Mapped[Producto] = relationship()


class Movimiento(db.Model):
    """Una fila del kardex: el movimiento y el saldo resultante después de aplicarlo.

    El id define el orden de registro (RN-13); el último movimiento de un producto es su saldo.
    """

    __tablename__ = "movimiento"
    __table_args__ = (
        CheckConstraint("tipo IN ('E', 'S')", name="ck_movimiento_tipo"),
        CheckConstraint("cantidad > 0", name="ck_movimiento_cantidad"),
        CheckConstraint("saldo_cantidad >= 0", name="ck_movimiento_saldo_cantidad"),
        CheckConstraint("saldo_valor >= 0", name="ck_movimiento_saldo_valor"),
        Index("ix_movimiento_producto", "producto_id", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    tipo: Mapped[str] = mapped_column(String(1))
    ref_codigo: Mapped[str] = mapped_column(String(12), unique=True)
    fecha: Mapped[date] = mapped_column(Date)
    cantidad: Mapped[int] = mapped_column(Integer)
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    costo_total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    saldo_cantidad: Mapped[int] = mapped_column(Integer)
    saldo_valor: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    saldo_costo_prom: Mapped[Decimal] = mapped_column(Numeric(14, 6))
