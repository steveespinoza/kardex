import threading

from tests.integracion.ayudas import crear_producto, entrada, salida


def test_salidas_simultaneas(app, client):
    """CA-16 · RN-10: dos salidas a la vez que juntas superan el stock; solo una se acepta."""
    arroz = crear_producto(client)
    entrada(client, arroz["id"], 10, "5.00")

    barrera = threading.Barrier(2)
    estados: dict[int, int] = {}

    def retirar(cantidad: int) -> None:
        cliente_propio = app.test_client()
        barrera.wait()
        estados[cantidad] = salida(cliente_propio, arroz["id"], cantidad).status_code

    hilos = [threading.Thread(target=retirar, args=(c,)) for c in (8, 5)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(timeout=60)

    assert sorted(estados.values()) == [201, 409]
    aceptada = next(c for c, estado in estados.items() if estado == 201)
    movimientos = client.get(f"/api/kardex/{arroz['id']}").get_json()["movimientos"]
    assert len(movimientos) == 2
    assert movimientos[-1]["saldo_cantidad"] == 10 - aceptada
