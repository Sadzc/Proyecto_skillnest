"""Pruebas parciales del componente construir_prompt (Bloque 39)."""

from src.rag.cadena_simulada import construir_prompt


def test_el_prompt_incluye_la_pregunta_y_el_contexto():
    frags = [{"fuente": "x", "texto": "dato1"}]
    prompt = construir_prompt("mi pregunta", frags)
    assert "mi pregunta" in prompt
    assert "dato1" in prompt


def test_varios_fragmentos_van_uno_por_linea():
    frags = [
        {"fuente": "a", "texto": "linea uno"},
        {"fuente": "b", "texto": "linea dos"},
    ]
    prompt = construir_prompt("q", frags)
    assert "- linea uno" in prompt
    assert "- linea dos" in prompt


def test_prompt_sin_fragmentos():
    prompt = construir_prompt("algo", [])
    assert "algo" in prompt


def test_contrato_prompt_es_string_con_contexto_y_pregunta():
    for frags in [[], [{"fuente": "x", "texto": "t"}]]:
        prompt = construir_prompt("q", frags)
        assert isinstance(prompt, str)
        assert "Contexto:" in prompt
        assert "Pregunta:" in prompt
