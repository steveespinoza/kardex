"""Códigos automáticos P-0001, E-0001, S-0001 (RN-1).

El número sale de una secuencia de PostgreSQL, que nunca entrega el mismo valor dos veces
aunque haya peticiones simultáneas. El formato se aplica en Python para que el código crezca
(P-10000) en vez de truncarse.
"""

from sqlalchemy import text
from sqlalchemy.orm import Session

SECUENCIAS = {
    "P": "producto_codigo_seq",
    "E": "entrada_codigo_seq",
    "S": "salida_codigo_seq",
}


def formatear_codigo(prefijo: str, numero: int) -> str:
    return f"{prefijo}-{numero:04d}"


def siguiente_codigo(sesion: Session, prefijo: str) -> str:
    secuencia = SECUENCIAS[prefijo]
    numero = sesion.execute(text(f"SELECT nextval('{secuencia}')")).scalar_one()
    return formatear_codigo(prefijo, numero)
