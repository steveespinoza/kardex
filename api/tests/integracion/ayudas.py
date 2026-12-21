"""Atajos para registrar datos a través de la API en las pruebas."""

HOY = "2026-12-20"

CAMPOS_CABECERA = ("proveedor", "nro_factura", "fecha_compra")


def categoria_id(client, nombre="Abarrotes"):
    categorias = client.get("/api/categorias").get_json()
    return next(c["id"] for c in categorias if c["nombre"] == nombre)


def datos_producto(client, nombre="Arroz", categoria="Abarrotes", unidad="kg"):
    return {"nombre": nombre, "categoria_id": categoria_id(client, categoria), "unidad": unidad}


def crear_producto(client, nombre="Arroz", categoria="Abarrotes", unidad="kg"):
    r = client.post("/api/productos", json=datos_producto(client, nombre, categoria, unidad))
    assert r.status_code == 201, r.get_json()
    return r.get_json()


class RespuestaEntrada:
    """Respuesta de una factura de una línea, vista como la de una sola entrada."""

    def __init__(self, respuesta):
        self._respuesta = respuesta
        self.status_code = respuesta.status_code

    def get_json(self):
        cuerpo = self._respuesta.get_json()
        return cuerpo["entradas"][0] if self.status_code == 201 else cuerpo


def entrada(client, producto_id, cantidad=10, costo="5.00", **extra):
    """Registra una entrada como factura de una sola línea (spec 005, RN-11).

    Los campos de `extra` que son de la cabecera (proveedor, n.º de factura, fecha) van a la
    cabecera; los demás, a la línea. Los errores de la línea llegan como `lineas.0.<campo>`.
    """
    cabecera = {"proveedor": "Distribuidora Sur", "nro_factura": "F001-123", "fecha_compra": HOY}
    linea = {"producto_id": producto_id, "cantidad": cantidad, "costo_unitario": costo}
    for campo, valor in extra.items():
        (cabecera if campo in CAMPOS_CABECERA else linea)[campo] = valor
    r = client.post("/api/entradas/factura", json={**cabecera, "lineas": [linea]})
    return RespuestaEntrada(r)


def salida(client, producto_id, cantidad, **extra):
    datos = {"producto_id": producto_id, "fecha_salida": HOY, "cantidad": cantidad}
    datos.update(extra)
    return client.post("/api/salidas", json=datos)


def producto_listado(client, producto_id):
    """El producto con su saldo actual, tal como lo entrega la API."""
    return client.get(f"/api/kardex/{producto_id}").get_json()["producto"]


def registros(client, ruta):
    """Los registros de la página pedida de una lista paginada."""
    r = client.get(ruta)
    assert r.status_code == 200, r.get_json()
    return r.get_json()["registros"]


def movimientos(client, producto_id, pagina=1):
    kardex = client.get(f"/api/kardex/{producto_id}?pagina={pagina}").get_json()
    return kardex["movimientos"]["registros"]


def error(respuesta):
    return respuesta.get_json()["error"]
