"""Pruebas de configuracion sin clave ni red (Bloque 39).

Verifica api/config.py con monkeypatch. Importa como modulo con importlib
porque api/ no es un paquete sino una app-dir de uvicorn.
"""

import importlib
import sys
import os

import pytest


def _importar_config(monkeypatch):
    """Importa api/config.py limpio, forzando recarga.

    El repo tiene un .env real con GEMINI_API_KEY (para correr sin Docker).
    config.py llama load_dotenv() al importarse, lo que repondria la clave
    que el test acaba de borrar con delenv. Se parchea dotenv.load_dotenv
    para que no pise las variables de entorno que el test ya controla.
    """
    import dotenv

    if monkeypatch is not None:
        monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **k: False)
    # Asegurar que api/ este en sys.path
    api_dir = os.path.join(os.path.dirname(__file__), "..", "..", "api")
    api_dir = os.path.abspath(api_dir)
    if api_dir not in sys.path:
        sys.path.insert(0, api_dir)
    # Forzar recarga para que lea las variables de entorno actuales
    if "config" in sys.modules:
        del sys.modules["config"]
    return importlib.import_module("config")


def test_entorno_por_defecto_es_desarrollo(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    config = _importar_config(monkeypatch)
    assert config.entorno() == "desarrollo"


def test_entorno_toma_el_valor_de_la_variable(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    config = _importar_config(monkeypatch)
    assert config.entorno() == "produccion"


def test_sin_clave_modelo_configurado_es_false(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    config = _importar_config(monkeypatch)
    assert config.modelo_configurado() is False


def test_con_clave_modelo_configurado_es_true(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")
    config = _importar_config(monkeypatch)
    assert config.modelo_configurado() is True


def test_clave_modelo_presente(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")
    config = _importar_config(monkeypatch)
    assert config.clave_modelo() == "test-key-123"


def test_sin_clave_pedirla_falla_nombrando_la_variable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    config = _importar_config(monkeypatch)
    with pytest.raises(config.ConfiguracionIncompleta, match="GEMINI_API_KEY"):
        config.clave_modelo()


def test_contrato_la_clave_es_un_texto_y_no_se_filtra_al_error(monkeypatch):
    """La clave, si existe, es str. Si no, ConfiguracionIncompleta no la muestra."""
    monkeypatch.setenv("GEMINI_API_KEY", "secreto")
    config = _importar_config(monkeypatch)
    assert isinstance(config.clave_modelo(), str)
    # Y sin clave, el mensaje no incluye ningun valor de clave
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    if "config" in sys.modules:
        del sys.modules["config"]
    config = importlib.import_module("config")
    try:
        config.clave_modelo()
    except config.ConfiguracionIncompleta as e:
        assert "secreto" not in str(e)
