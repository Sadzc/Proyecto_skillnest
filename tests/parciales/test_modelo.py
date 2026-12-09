"""Pruebas parciales del componente generar — ModeloSimulado (Bloque 39)."""

from src.cadena_b39 import ModeloSimulado, ModeloEspia, construir_prompt


def test_responde_con_lo_que_dice_el_contexto():
    modelo = ModeloSimulado()
    frags = [{"fuente": "x", "texto": "Ciudad de origen de la ruta."}]
    prompt = construir_prompt("origen", frags)
    assert modelo.generar(prompt) == "Ciudad de origen de la ruta."


def test_sin_contexto_devuelve_fallback():
    modelo = ModeloSimulado()
    prompt = construir_prompt("nada", [])
    resultado = modelo.generar(prompt)
    assert "No encuentro" in resultado


def test_espia_registra_prompt():
    espia = ModeloEspia()
    espia.generar("hola")
    espia.generar("chau")
    assert len(espia.prompts) == 2
    assert espia.prompts[0] == "hola"


def test_contrato_devuelve_un_texto():
    modelo = ModeloSimulado()
    for frags in [[], [{"fuente": "x", "texto": "dato"}]]:
        prompt = construir_prompt("q", frags)
        resultado = modelo.generar(prompt)
        assert isinstance(resultado, str)
        assert len(resultado) > 0
