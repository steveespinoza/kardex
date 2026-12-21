from datetime import date

import pytest

# Fecha fija para que las pruebas de "fecha futura" no dependan del día en que se ejecutan.
HOY = date(2026, 12, 20)


@pytest.fixture
def hoy(monkeypatch) -> date:
    monkeypatch.setattr("app.fechas.hoy", lambda: HOY)
    return HOY
