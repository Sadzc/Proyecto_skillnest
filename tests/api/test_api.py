"""Bloque 36 · Ejecuta la tabla de casos (api/casos.py) desde dentro, sin servidor.

Gemini va SIMULADO: logica.responder se reemplaza por una respuesta fija, como en test_gate2.py.
Así la suite es rápida, gratis y repetible; prueba la capa HTTP (validación, formato, errores).
El servicio con Gemini real se prueba desde fuera con api/cliente_externo.py y api/registrar_pruebas.py.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "api"))

import logica  # noqa: E402
from casos import CASOS, ejecutar_caso  # noqa: E402
from main import app  # noqa: E402

cliente = TestClient(app, raise_server_exceptions=False)


def responder_simulado(pregunta):
    """Misma forma que logica.responder: (texto, fuentes, trace_id)."""
    if "route_id" in pregunta:
        return ("route_id es el identificador de la ruta [1].",
                ["schema.yml > dim_routes.route_id"], "trace-simulado")
    return "No tengo informacion suficiente y verificada para responder esto.", [], "trace-simulado"


@pytest.fixture(autouse=True)
def gemini_simulado(monkeypatch):
    monkeypatch.setattr(logica, "responder", responder_simulado)
    # /salud depende de que haya clave: se usa una falsa para no depender del .env de cada equipo.
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso):
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert ok, (
        f"{caso['id']}: esperado {caso['estado']} con "
        f"{caso['contiene']!r}, obtenido {estado}: {cuerpo[:80]}"
    )