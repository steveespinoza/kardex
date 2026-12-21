"""Datos de prueba para demostraciones: 40 productos, 100 entradas y 100 salidas (spec 005).

Nada se escribe a mano: productos, facturas y salidas pasan por los mismos servicios que usa
la web, así que los códigos, el promedio ponderado y el control de stock son los reales (RN-17).
El generador usa una semilla fija y fechas relativas a hoy: dos cargas el mismo día dejan
exactamente los mismos datos (RN-20).
"""

import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select, text

from app.extensions import db
from app.models import Categoria
from app.services import inventario
from app.services.codigos import SECUENCIAS

SEMILLA = 2026
DIAS = 90  # las fechas van de hoy − 89 a hoy (RN-18)
FACTURAS = 20
LINEAS_POR_FACTURA = 5  # 20 × 5 = 100 entradas
SALIDAS = 100
MAXIMO_POR_SALIDA = 15

# (nombre, categoría, unidad, costo base en soles sin IGV): 4 por categoría inicial (RN-14).
PRODUCTOS = (
    ("Arroz extra", "Abarrotes", "kg", "4.20"),
    ("Azúcar rubia", "Abarrotes", "kg", "3.80"),
    ("Fideos tallarín", "Abarrotes", "paquete", "2.60"),
    ("Aceite vegetal", "Abarrotes", "litro", "8.50"),
    ("Gaseosa 500 ml", "Bebidas", "unidad", "2.10"),
    ("Agua mineral 625 ml", "Bebidas", "unidad", "1.20"),
    ("Jugo de naranja", "Bebidas", "litro", "5.40"),
    ("Cerveza en lata", "Bebidas", "unidad", "3.90"),
    ("Leche evaporada", "Lácteos", "unidad", "3.60"),
    ("Yogur de fresa", "Lácteos", "litro", "6.80"),
    ("Queso fresco", "Lácteos", "kg", "18.50"),
    ("Mantequilla", "Lácteos", "unidad", "7.90"),
    ("Pollo entero", "Carnes y embutidos", "kg", "9.80"),
    ("Carne molida", "Carnes y embutidos", "kg", "22.00"),
    ("Hot dog", "Carnes y embutidos", "paquete", "6.50"),
    ("Jamón inglés", "Carnes y embutidos", "kg", "28.00"),
    ("Papa amarilla", "Frutas y verduras", "kg", "3.20"),
    ("Cebolla roja", "Frutas y verduras", "kg", "2.40"),
    ("Plátano de seda", "Frutas y verduras", "docena", "4.50"),
    ("Limón", "Frutas y verduras", "kg", "3.50"),
    ("Pan francés", "Panadería", "unidad", "0.20"),
    ("Pan de molde", "Panadería", "paquete", "7.20"),
    ("Keke de vainilla", "Panadería", "unidad", "12.00"),
    ("Galletas de soda", "Panadería", "paquete", "1.10"),
    ("Papas fritas", "Snacks y golosinas", "bolsa", "2.30"),
    ("Chocolate de leche", "Snacks y golosinas", "unidad", "1.80"),
    ("Caramelos surtidos", "Snacks y golosinas", "bolsa", "4.60"),
    ("Maní salado", "Snacks y golosinas", "bolsa", "2.90"),
    ("Detergente en polvo", "Limpieza", "kg", "8.90"),
    ("Lejía", "Limpieza", "litro", "3.10"),
    ("Lavavajilla en pasta", "Limpieza", "unidad", "4.20"),
    ("Papel higiénico", "Limpieza", "paquete", "11.50"),
    ("Jabón de tocador", "Cuidado personal", "unidad", "2.50"),
    ("Champú", "Cuidado personal", "unidad", "14.90"),
    ("Pasta dental", "Cuidado personal", "unidad", "5.30"),
    ("Desodorante", "Cuidado personal", "unidad", "10.80"),
    ("Pilas AA", "Otros", "paquete", "6.00"),
    ("Soga de nylon", "Otros", "metro", "0.90"),
    ("Fósforos", "Otros", "caja", "1.50"),
    ("Bolsas de basura", "Otros", "paquete", "4.80"),
)

# Nombres genéricos inventados, sin relación con empresas reales.
PROVEEDORES = (
    "Distribuidora Andina",
    "Comercial del Sur",
    "Mayorista Central",
    "Abastecedora Norte",
    "Proveedora La Esquina",
)


@dataclass(frozen=True)
class Resumen:
    productos: int
    entradas: int
    salidas: int


def vaciar_inventario() -> None:
    """Borra productos, entradas, salidas y movimientos y reinicia los códigos (RN-19).

    Las categorías se conservan.
    """
    db.session.execute(text("TRUNCATE movimiento, salida, entrada, producto RESTART IDENTITY"))
    for secuencia in SECUENCIAS.values():
        db.session.execute(text(f"ALTER SEQUENCE {secuencia} RESTART WITH 1"))
    db.session.commit()


def _costo(azar: random.Random, base: str) -> Decimal:
    """Costo base ± 10 %, al céntimo y nunca menor que S/ 0.01."""
    factor = Decimal(azar.randint(90, 110)) / 100
    return max(Decimal("0.01"), inventario.a_centimos(Decimal(base) * factor))


def _crear_productos() -> list[tuple[int, str]]:
    """Crea los 40 productos. Devuelve (id, costo base) en el orden de PRODUCTOS."""
    categorias = {c.nombre: c.id for c in db.session.scalars(select(Categoria))}
    creados = []
    for nombre, categoria, unidad, costo in PRODUCTOS:
        producto = inventario.crear_producto(nombre, categorias[categoria], unidad)
        creados.append((producto.id, costo))
    return creados


def _facturas(azar: random.Random, productos: list[tuple[int, str]]) -> list[tuple[int, list]]:
    """20 facturas de 5 productos distintos, con el día (0 a 89) en que se reciben.

    Las 8 primeras, en las tres primeras semanas, cubren los 40 productos (RN-15).
    """
    barajados = productos[:]
    azar.shuffle(barajados)
    n = LINEAS_POR_FACTURA
    grupos = [barajados[i : i + n] for i in range(0, len(barajados), n)]
    while len(grupos) < FACTURAS:
        grupos.append(azar.sample(productos, LINEAS_POR_FACTURA))
    iniciales = len(productos) // LINEAS_POR_FACTURA
    dias = [3 * i for i in range(iniciales)]
    dias += sorted(azar.sample(range(3 * iniciales, DIAS), FACTURAS - iniciales))
    return list(zip(dias, grupos, strict=True))


def poblar(hoy: date) -> Resumen:
    """Carga los datos de prueba sobre un inventario vacío (ver vaciar_inventario)."""
    azar = random.Random(SEMILLA)
    inicio = hoy - timedelta(days=DIAS - 1)
    productos = _crear_productos()

    # Eventos ordenados por día; dentro de un mismo día, las compras antes que las ventas.
    eventos = [(dia, 0, n, grupo) for n, (dia, grupo) in enumerate(_facturas(azar, productos))]
    eventos += [(azar.randint(1, DIAS - 1), 1, n, None) for n in range(SALIDAS)]
    eventos.sort(key=lambda e: e[:3])

    stock = {producto_id: 0 for producto_id, _ in productos}
    entradas = salidas = 0
    for dia, tipo, numero, grupo in eventos:
        fecha = inicio + timedelta(days=dia)
        if tipo == 0:
            indice = numero % len(PROVEEDORES)
            lineas = [
                inventario.LineaEntrada(producto_id, azar.randint(5, 60), _costo(azar, costo))
                for producto_id, costo in grupo
            ]
            inventario.registrar_factura(
                PROVEEDORES[indice], f"F00{indice + 1}-{1000 + numero:06d}", fecha, lineas
            )
            for linea in lineas:
                stock[linea.producto_id] += linea.cantidad
            entradas += len(lineas)
        else:
            con_stock = sorted(p for p, cantidad in stock.items() if cantidad > 0)
            producto_id = azar.choice(con_stock)
            disponible = stock[producto_id]
            # Una de cada diez salidas se lleva todo: así algunos productos quedan sin stock.
            if azar.random() < 0.1:
                cantidad = disponible
            else:
                cantidad = azar.randint(1, min(disponible, MAXIMO_POR_SALIDA))
            inventario.registrar_salida(producto_id, fecha, cantidad)
            stock[producto_id] -= cantidad
            salidas += 1
    return Resumen(len(productos), entradas, salidas)
