"""Atajos para registrar datos a través de la API en las pruebas."""

HOY = "2026-12-20"


def categoria_id(client, nombre="Abarrotes"):
    categorias = client.get("/api/categorias").get_json()
    return next(c["id"] for c in categorias if c["nombre"] == nombre)


def datos_producto(client, nombre="Arroz", categoria="Abarrotes", unidad="kg"):
    return {"nombre": nombre, "categoria_id": categoria_id(client, categoria), "unidad": unidad}


def crear_producto(client, nombre="Arroz", categoria="Abarrotes", unidad="kg"):
    r = client.post("/api/productos", json=datos_producto(client, nombre, categoria, unidad))
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def entrada(client, producto_id, cantidad=10, costo="5.00", **extra):
    datos = {
        "producto_id": producto_id,
        "proveedor": "Distribuidora Sur",
        "nro_factura": "F001-123",
        "fecha_compra": HOY,
        "cantidad": cantidad,
        "costo_unitario": costo,
    }
    datos.update(extra)
    return client.post("/api/entradas", json=datos)


def salida(client, producto_id, cantidad, **extra):
    datos = {"producto_id": producto_id, "fecha_salida": HOY, "cantidad": cantidad}
    datos.update(extra)
    return client.post("/api/salidas", json=datos)


def producto_listado(client, producto_id):
    return next(p for p in client.get("/api/productos").get_json() if p["id"] == producto_id)


def error(respuesta):
    return respuesta.get_json()["error"]
