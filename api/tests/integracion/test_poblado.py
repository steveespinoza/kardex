"""Comando de carga de datos de prueba (spec 005, RN-13 a RN-20)."""

from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select

from app.catalogos import CATEGORIAS_INICIALES
from app.extensions import db
from app.models import Categoria, Entrada, Movimiento, Producto, Salida
from app.services.inventario import SALDO_INICIAL, calcular_entrada, calcular_salida
from tests.conftest import HOY
from tests.integracion.ayudas import crear_producto


def poblar(app, *argumentos):
    return app.test_cli_runner().invoke(args=["poblar", *argumentos])


def contar(modelo) -> int:
    return db.session.query(modelo).count()


def foto(app) -> dict:
    """Todo lo que la carga deja en la base, para comparar dos ejecuciones."""
    with app.app_context():
        return {
            "productos": [
                (p.codigo, p.nombre, p.categoria.nombre, p.unidad)
                for p in db.session.scalars(select(Producto).order_by(Producto.id))
            ],
            "entradas": [
                (e.codigo, e.producto.codigo, e.proveedor, e.nro_factura, e.fecha_compra)
                for e in db.session.scalars(select(Entrada).order_by(Entrada.id))
            ],
            "movimientos": [
                (m.ref_codigo, m.producto_id, m.fecha, m.cantidad, m.costo_total, m.saldo_valor)
                for m in db.session.scalars(select(Movimiento).order_by(Movimiento.id))
            ],
        }


def test_sin_confirmacion_no_cambia_nada(app, client):
    """CA-17 · RN-19"""
    crear_producto(client, "Arroz")
    resultado = poblar(app)
    assert resultado.exit_code != 0
    assert "--confirmar" in resultado.output
    with app.app_context():
        assert [p.nombre for p in db.session.scalars(select(Producto))] == ["Arroz"]


def test_carga_datos_coherentes_y_repetibles(app):
    """CA-18 a CA-21 · RN-13 a RN-20"""
    primera = poblar(app, "--confirmar")
    assert primera.exit_code == 0, primera.output
    antes = foto(app)

    segunda = poblar(app, "--confirmar")
    assert segunda.exit_code == 0, segunda.output
    assert "40 productos, 100 entradas y 100 salidas" in segunda.output
    assert foto(app) == antes  # CA-21 · RN-20

    with app.app_context():
        # CA-18 · RN-13, RN-19
        assert (contar(Producto), contar(Entrada), contar(Salida)) == (40, 100, 100)
        categorias = set(db.session.scalars(select(Categoria.nombre)))
        assert categorias == set(CATEGORIAS_INICIALES)

        productos = list(db.session.scalars(select(Producto).order_by(Producto.id)))
        assert productos[0].codigo == "P-0001"
        assert db.session.scalars(select(Entrada.codigo).order_by(Entrada.id)).first() == "E-0001"
        assert db.session.scalars(select(Salida.codigo).order_by(Salida.id)).first() == "S-0001"

        # RN-14: los 40 productos se reparten entre las 10 categorías.
        assert {p.categoria.nombre for p in productos} == set(CATEGORIAS_INICIALES)

        # RN-15: facturas de varios productos y pocos proveedores.
        entradas = list(db.session.scalars(select(Entrada)))
        assert len({e.proveedor for e in entradas}) <= 5
        lineas_por_factura = defaultdict(int)
        for e in entradas:
            lineas_por_factura[(e.proveedor, e.nro_factura)] += 1
        assert min(lineas_por_factura.values()) > 1

        movimientos = list(db.session.scalars(select(Movimiento).order_by(Movimiento.id)))
        por_producto = defaultdict(list)
        for m in movimientos:
            por_producto[m.producto_id].append(m)

        # CA-19 · RN-15, RN-16, RN-18
        assert all(any(m.tipo == "E" for m in por_producto[p.id]) for p in productos)
        assert all(m.saldo_cantidad >= 0 for m in movimientos)
        assert all(HOY - timedelta(days=89) <= m.fecha <= HOY for m in movimientos)
        fechas = [m.fecha for m in movimientos]
        assert fechas == sorted(fechas)
        assert any(movs[-1].saldo_cantidad == 0 for movs in por_producto.values())

        # CA-20 · RN-17: los saldos guardados son los del promedio ponderado.
        for movs in por_producto.values():
            saldo = SALDO_INICIAL
            for m in movs:
                if m.tipo == "E":
                    resultado = calcular_entrada(saldo, m.cantidad, m.costo_unitario)
                else:
                    resultado = calcular_salida(saldo, m.cantidad)
                saldo = resultado.saldo
                assert (m.costo_total, m.saldo_cantidad, m.saldo_valor, m.saldo_costo_prom) == (
                    resultado.costo_total,
                    saldo.cantidad,
                    saldo.valor,
                    saldo.costo_promedio,
                )
