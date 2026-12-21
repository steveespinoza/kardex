"""Unidades de una lista fija y categorías en una tabla propia (spec 004).

- Colación `sin_tildes` (ICU, nivel 1): compara sin mayúsculas ni tildes.
- Tabla `categoria` con nombre único bajo esa colación y las 10 categorías iniciales.
- `producto.categoria` (texto) pasa a `producto.categoria_id` (clave foránea).
- `producto.unidad` solo admite las 10 unidades de la lista.

Los productos previos no se conservan tal cual (RN-9): su categoría pasa a la que coincida
o a «Otros», y su unidad a la que coincida o a «unidad», para no borrar movimientos.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-21
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# Copias fijas de esta versión (una migración no debe depender del código que cambia).
UNIDADES = ("unidad", "kg", "g", "litro", "ml", "metro", "caja", "paquete", "docena", "bolsa")
CATEGORIAS = (
    "Abarrotes",
    "Bebidas",
    "Lácteos",
    "Carnes y embutidos",
    "Frutas y verduras",
    "Panadería",
    "Snacks y golosinas",
    "Limpieza",
    "Cuidado personal",
    "Otros",
)
LISTA_UNIDADES = ", ".join(f"'{u}'" for u in UNIDADES)


def upgrade():
    op.execute(
        "CREATE COLLATION sin_tildes "
        "(provider = icu, locale = 'und-u-ks-level1', deterministic = false)"
    )
    categoria = op.create_table(
        "categoria",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(60, collation="sin_tildes"), nullable=False),
        sa.UniqueConstraint("nombre", name="uq_categoria_nombre"),
        sa.CheckConstraint(
            '(nombre COLLATE "C") = btrim(nombre COLLATE "C") AND nombre <> \'\'',
            name="ck_categoria_nombre",
        ),
    )
    op.bulk_insert(categoria, [{"nombre": nombre} for nombre in CATEGORIAS])

    op.add_column("producto", sa.Column("categoria_id", sa.Integer(), nullable=True))
    op.execute(
        """
        UPDATE producto p SET categoria_id = COALESCE(
            (SELECT c.id FROM categoria c WHERE c.nombre = btrim(p.categoria) COLLATE sin_tildes),
            (SELECT c.id FROM categoria c WHERE c.nombre = 'Otros')
        )
        """
    )
    op.alter_column("producto", "categoria_id", nullable=False)
    op.create_foreign_key(
        "fk_producto_categoria",
        "producto",
        "categoria",
        ["categoria_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.drop_column("producto", "categoria")

    op.execute(
        f"""
        UPDATE producto SET unidad = CASE
            WHEN lower(btrim(unidad)) IN ({LISTA_UNIDADES}) THEN lower(btrim(unidad))
            ELSE 'unidad'
        END
        """
    )
    op.create_check_constraint("ck_producto_unidad", "producto", f"unidad IN ({LISTA_UNIDADES})")


def downgrade():
    op.drop_constraint("ck_producto_unidad", "producto", type_="check")
    op.add_column("producto", sa.Column("categoria", sa.String(60), nullable=True))
    op.execute(
        "UPDATE producto p SET categoria = c.nombre FROM categoria c WHERE c.id = p.categoria_id"
    )
    op.alter_column("producto", "categoria", nullable=False)
    op.drop_constraint("fk_producto_categoria", "producto", type_="foreignkey")
    op.drop_column("producto", "categoria_id")
    op.drop_table("categoria")
    op.execute("DROP COLLATION sin_tildes")
