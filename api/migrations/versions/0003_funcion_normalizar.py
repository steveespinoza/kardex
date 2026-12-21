"""Función normalizar() para buscar productos sin mayúsculas ni tildes (spec 005).

Hace lo mismo que normalizar() de web/src/utils/busqueda.js: quita los espacios extremos,
pasa a minúsculas y quita los acentos, pero conserva la ñ, que en español es otra letra.
Por eso no sirven la colación sin_tildes ni unaccent, que tratan la ñ como n.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-21
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        r"""
        CREATE FUNCTION normalizar(texto text) RETURNS text
        LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
        RETURN regexp_replace(
            regexp_replace(normalize(lower(btrim(texto)), NFD), 'n' || U&'\0303', 'ñ', 'g'),
            '[\u0300-\u036f]', '', 'g'
        )
        """
    )


def downgrade():
    op.execute("DROP FUNCTION normalizar(text)")
