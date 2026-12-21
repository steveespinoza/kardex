"""Esquema inicial del kardex: productos, entradas, salidas, movimientos y secuencias de códigos.

Revision ID: 0001
Revises:
Create Date: 2026-12-20
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SECUENCIAS = ("producto_codigo_seq", "entrada_codigo_seq", "salida_codigo_seq")


def upgrade():
    for secuencia in SECUENCIAS:
        op.execute(sa.schema.CreateSequence(sa.Sequence(secuencia)))

    op.create_table(
        "producto",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(12), nullable=False, unique=True),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("categoria", sa.String(60), nullable=False),
        sa.Column("unidad", sa.String(20), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index(
        "ux_producto_nombre", "producto", [sa.text("lower(nombre)")], unique=True
    )

    op.create_table(
        "entrada",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(12), nullable=False, unique=True),
        sa.Column("producto_id", sa.Integer(), sa.ForeignKey("producto.id"), nullable=False),
        sa.Column("proveedor", sa.String(120), nullable=False),
        sa.Column("nro_factura", sa.String(30), nullable=False),
        sa.Column("fecha_compra", sa.Date(), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("costo_unitario", sa.Numeric(12, 2), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("cantidad > 0", name="ck_entrada_cantidad"),
        sa.CheckConstraint("costo_unitario > 0", name="ck_entrada_costo_unitario"),
    )

    op.create_table(
        "salida",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(12), nullable=False, unique=True),
        sa.Column("producto_id", sa.Integer(), sa.ForeignKey("producto.id"), nullable=False),
        sa.Column("fecha_salida", sa.Date(), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("cantidad > 0", name="ck_salida_cantidad"),
    )

    op.create_table(
        "movimiento",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("producto_id", sa.Integer(), sa.ForeignKey("producto.id"), nullable=False),
        sa.Column("tipo", sa.String(1), nullable=False),
        sa.Column("ref_codigo", sa.String(12), nullable=False, unique=True),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("costo_unitario", sa.Numeric(14, 6), nullable=False),
        sa.Column("costo_total", sa.Numeric(14, 2), nullable=False),
        sa.Column("saldo_cantidad", sa.Integer(), nullable=False),
        sa.Column("saldo_valor", sa.Numeric(14, 2), nullable=False),
        sa.Column("saldo_costo_prom", sa.Numeric(14, 6), nullable=False),
        sa.CheckConstraint("tipo IN ('E', 'S')", name="ck_movimiento_tipo"),
        sa.CheckConstraint("cantidad > 0", name="ck_movimiento_cantidad"),
        sa.CheckConstraint("saldo_cantidad >= 0", name="ck_movimiento_saldo_cantidad"),
        sa.CheckConstraint("saldo_valor >= 0", name="ck_movimiento_saldo_valor"),
    )
    op.create_index("ix_movimiento_producto", "movimiento", ["producto_id", "id"])


def downgrade():
    op.drop_index("ix_movimiento_producto", table_name="movimiento")
    op.drop_table("movimiento")
    op.drop_table("salida")
    op.drop_table("entrada")
    op.drop_index("ux_producto_nombre", table_name="producto")
    op.drop_table("producto")
    for secuencia in SECUENCIAS:
        op.execute(sa.schema.DropSequence(sa.Sequence(secuencia)))
