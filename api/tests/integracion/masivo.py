"""Inserciones directas para las pruebas de paginación.

Crear decenas de registros por la API haría muy lentas las pruebas contra la base remota.
Aquí se insertan en una sola transacción: sirven para probar listas y orden, no cálculos.
"""

from datetime import date, timedelta
from decimal import Decimal

from app.extensions import db
from app.models import Categoria, Movimiento, Producto, Salida
from app.services.codigos import siguiente_codigo

DIA = date(2026, 12, 1)


def insertar_productos(app, nombres: list[str]) -> list[int]:
    """Crea productos con código consecutivo, en el orden recibido. Devuelve sus ids."""
    with app.app_context():
        categoria = db.session.query(Categoria).filter_by(nombre="Otros").one()
        productos = [
            Producto(
                codigo=siguiente_codigo(db.session, "P"),
                nombre=nombre,
                categoria_id=categoria.id,
                unidad="unidad",
            )
            for nombre in nombres
        ]
        db.session.add_all(productos)
        db.session.commit()
        return [p.id for p in productos]


def insertar_movimientos(app, producto_id: int, cantidad: int) -> None:
    """Agrega entradas de 1 unidad a S/ 1.00: solo movimientos, sin la tabla de entradas."""
    with app.app_context():
        for i in range(1, cantidad + 1):
            db.session.add(
                Movimiento(
                    producto_id=producto_id,
                    tipo="E",
                    ref_codigo=siguiente_codigo(db.session, "E"),
                    fecha=DIA,
                    cantidad=1,
                    costo_unitario=Decimal("1"),
                    costo_total=Decimal("1.00"),
                    saldo_cantidad=i,
                    saldo_valor=Decimal(i),
                    saldo_costo_prom=Decimal("1"),
                )
            )
        db.session.commit()


def insertar_salidas(app, producto_id: int, cantidad: int) -> None:
    """Agrega salidas de 1 unidad con su movimiento, una por día desde DIA."""
    with app.app_context():
        for i in range(cantidad):
            codigo = siguiente_codigo(db.session, "S")
            fecha = DIA + timedelta(days=i % 20)
            db.session.add(
                Salida(codigo=codigo, producto_id=producto_id, fecha_salida=fecha, cantidad=1)
            )
            db.session.add(
                Movimiento(
                    producto_id=producto_id,
                    tipo="S",
                    ref_codigo=codigo,
                    fecha=fecha,
                    cantidad=1,
                    costo_unitario=Decimal("1"),
                    costo_total=Decimal("1.00"),
                    saldo_cantidad=0,
                    saldo_valor=Decimal("0.00"),
                    saldo_costo_prom=Decimal("1"),
                )
            )
        db.session.commit()
