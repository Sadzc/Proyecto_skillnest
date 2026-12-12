"""Pruebas del respaldo del modelo (Bloque 41): elección y contrato de respuesta.

Sin red ni clave (salvo el caso real, opcional). config.py, respaldo.py y logica.py leen
las variables de entorno en cada llamada -no las cachean al importar-, asi que alcanza con
monkeypatch.setenv/delenv: no hace falta recargar los modulos como en test_config.py.
"""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "api"))

import logica  # noqa: E402
import respaldo  # noqa: E402
from main import app  # noqa: E402

cliente = TestClient(app, raise_server_exceptions=False)

PREGUNTA_CONOCIDA = "¿Qué significa route_id?"
PREGUNTA_SIN_CONTEXTO = "pregunta sin relacion alguna con el esquema xyz123"


def _preparar(monkeypatch, modo=None, clave=None, permitir_respaldo=None):
    """Fija (o borra) MODO_MODELO, GEMINI_API_KEY y PERMITIR_RESPALDO para esta prueba."""
    if modo is None:
        monkeypatch.delenv("MODO_MODELO", raising=False)
    else:
        monkeypatch.setenv("MODO_MODELO", modo)
    if clave is None:
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    else:
        monkeypatch.setenv("GEMINI_API_KEY", clave)
    if permitir_respaldo is None:
        monkeypatch.delenv("PERMITIR_RESPALDO", raising=False)
    else:
        monkeypatch.setenv("PERMITIR_RESPALDO", permitir_respaldo)


# ── elegir_modelo(): las 4 combinaciones ──────────────────────────────────────


def test_modo_simulado_elige_simulado(monkeypatch):
    _preparar(monkeypatch, modo="simulado")
    assert respaldo.elegir_modelo() == "simulado"


def test_real_con_clave_elige_real(monkeypatch):
    _preparar(monkeypatch, modo="real", clave="clave-de-prueba")
    assert respaldo.elegir_modelo() == "real"


def test_real_sin_clave_con_respaldo_permitido_elige_respaldo(monkeypatch):
    _preparar(monkeypatch, modo="real", clave=None, permitir_respaldo="1")
    assert respaldo.elegir_modelo() == "respaldo"


def test_real_sin_clave_sin_respaldo_falla_a_la_vista(monkeypatch):
    _preparar(monkeypatch, modo="real", clave=None, permitir_respaldo=None)
    with pytest.raises(respaldo.ModeloNoDisponible, match="GEMINI_API_KEY"):
        respaldo.elegir_modelo()


def test_permitir_respaldo_con_el_real_disponible_no_cambia_nada(monkeypatch):
    """PERMITIR_RESPALDO=1 solo importa cuando falta el real: con clave, se sigue usando el real."""
    _preparar(monkeypatch, modo="real", clave="clave-de-prueba", permitir_respaldo="1")
    assert respaldo.elegir_modelo() == "real"


def test_motivo_real_no_disponible_sin_clave(monkeypatch):
    _preparar(monkeypatch, clave=None)
    assert respaldo.motivo_real_no_disponible() == "falta GEMINI_API_KEY"


def test_motivo_real_no_disponible_con_clave_es_none(monkeypatch):
    _preparar(monkeypatch, clave="clave-de-prueba")
    assert respaldo.motivo_real_no_disponible() is None


def test_el_mensaje_de_error_no_incluye_ningun_valor_de_clave(monkeypatch):
    _preparar(monkeypatch, modo="real", clave=None, permitir_respaldo=None)
    with pytest.raises(respaldo.ModeloNoDisponible) as exc_info:
        respaldo.elegir_modelo()
    mensaje = str(exc_info.value)
    assert "GEMINI_API_KEY" in mensaje
    assert "AIza" not in mensaje


# ── Pruebas de contrato: logica.responder() con cada modelo ──────────────────


def _verificar_contrato(revisar_sin_contexto=True):
    texto, fuentes, trace_id = logica.responder(PREGUNTA_CONOCIDA)
    assert isinstance(texto, str) and texto
    assert isinstance(fuentes, list)
    assert isinstance(trace_id, str) and trace_id

    if revisar_sin_contexto:
        texto2, fuentes2, _ = logica.responder(PREGUNTA_SIN_CONTEXTO)
        assert "No encuentro" in texto2
        assert fuentes2 == []


def test_contrato_simulado(monkeypatch):
    _preparar(monkeypatch, modo="simulado")
    _verificar_contrato()


def test_contrato_respaldo(monkeypatch):
    _preparar(monkeypatch, modo="real", clave=None, permitir_respaldo="1")
    _verificar_contrato()


def test_contrato_real(monkeypatch):
    if os.environ.get("PROBAR_MODELO_REAL") != "1":
        pytest.skip(
            "necesita PROBAR_MODELO_REAL=1 y una GEMINI_API_KEY real en el entorno; "
            "se omite por omision para no gastar cuota de Gemini"
        )
    # No se toca GEMINI_API_KEY: se usa la que ya cargó config.py desde el .env real.
    monkeypatch.setenv("MODO_MODELO", "real")
    monkeypatch.delenv("PERMITIR_RESPALDO", raising=False)
    # El texto de "sin contexto" del modelo real lo genera Gemini, no una frase fija: no se compara.
    _verificar_contrato(revisar_sin_contexto=False)


# ── /salud: modelo_activo ─────────────────────────────────────────────────────


def test_salud_modelo_activo_simulado(monkeypatch):
    _preparar(monkeypatch, modo="simulado")
    r = cliente.get("/salud")
    assert r.status_code == 200
    assert r.json()["modelo_activo"] == "simulado"


def test_salud_modelo_activo_real(monkeypatch):
    _preparar(monkeypatch, modo="real", clave="clave-de-prueba")
    r = cliente.get("/salud")
    assert r.status_code == 200
    datos = r.json()
    assert datos["modelo_activo"] == "real"
    assert datos["modelo"] == "configurado"


def test_salud_modelo_activo_respaldo(monkeypatch):
    _preparar(monkeypatch, modo="real", clave=None, permitir_respaldo="1")
    r = cliente.get("/salud")
    assert r.status_code == 200
    datos = r.json()
    assert datos["modelo_activo"] == "respaldo"
    assert datos["modelo"] == "sin clave"


def test_salud_503_sin_modelo_ni_permiso(monkeypatch):
    _preparar(monkeypatch, modo="real", clave=None, permitir_respaldo=None)
    r = cliente.get("/salud")
    assert r.status_code == 503
    datos = r.json()
    assert datos["estado"] == "error"
    assert datos["modelo_activo"] == "ninguno"
    assert "GEMINI_API_KEY" in datos["motivo"]


# ── /consultas: 503 cuando no hay modelo disponible ───────────────────────────


def test_consultas_503_sin_modelo_ni_permiso(monkeypatch):
    _preparar(monkeypatch, modo="real", clave=None, permitir_respaldo=None)
    r = cliente.post("/consultas", json={"pregunta": PREGUNTA_CONOCIDA})
    assert r.status_code == 503
    datos = r.json()
    assert datos["codigo"] == "modelo_no_disponible"
    assert "falta GEMINI_API_KEY" in datos["mensaje"]  # el nombre de la variable, nunca su valor
    assert "AIza" not in datos["mensaje"]
