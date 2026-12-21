"""Listas fijas del kardex.

Las unidades viven solo aquí (la base las protege con un CHECK y la web las pide a la API).
Las categorías iniciales las carga la migración 0002; después solo se agregan por SQL.
"""

UNIDADES = ("unidad", "kg", "g", "litro", "ml", "metro", "caja", "paquete", "docena", "bolsa")

CATEGORIAS_INICIALES = (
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
