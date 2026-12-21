"""Comandos de consola: `flask --app wsgi <comando>`."""

import click
from flask import Flask

from app import fechas
from app.extensions import db
from app.services import poblado


def registrar_comandos(app: Flask) -> None:
    @app.cli.command("poblar")
    @click.option(
        "--confirmar",
        is_flag=True,
        help="Confirma que se borren los productos, entradas y salidas de la base.",
    )
    def poblar(confirmar: bool) -> None:
        """Reemplaza el inventario por datos de prueba (spec 005)."""
        url = db.engine.url
        click.echo(f"Base de datos: {url.host}/{url.database}")
        if not confirmar:
            click.echo(
                "Esto BORRA todos los productos, entradas y salidas de esa base. "
                "Para continuar, vuelve a ejecutar con --confirmar."
            )
            raise SystemExit(1)
        poblado.vaciar_inventario()
        resumen = poblado.poblar(fechas.hoy())
        click.echo(
            f"{resumen.productos} productos, {resumen.entradas} entradas y "
            f"{resumen.salidas} salidas cargados."
        )
