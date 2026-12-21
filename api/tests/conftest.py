from datetime import date

import pytest

# Fecha fija para que las pruebas de "fecha futura" no dependan del día en que se ejecutan.
HOY = date(2026, 12, 20)


@pytest.fixture(autouse=True)
def sin_claude_real(monkeypatch):
    """Ninguna prueba llama al servicio de IA real (spec 006, RN-17)."""

    def prohibido():
        raise AssertionError("Las pruebas no deben usar Claude real: instala un cliente falso")

    monkeypatch.setattr("app.services.asistente.crear_cliente", prohibido)


@pytest.fixture
def hoy(monkeypatch) -> date:
    monkeypatch.setattr("app.fechas.hoy", lambda: HOY)
    return HOY
