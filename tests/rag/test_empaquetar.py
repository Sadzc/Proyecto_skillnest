"""Pruebas parciales del componente empaquetar (Bloque 39)."""

from src.rag.cadena_simulada import empaquetar


def test_devuelve_texto_y_fuentes():
    texto, fuentes = empaquetar("resp", [{"fuente": "a", "texto": "t"}])
    assert texto == "resp"
    assert fuentes == ["a"]


def test_no_repite_fuentes():
    frags = [
        {"fuente": "schema.yml > fct_revenue.route_id", "texto": "a"},
        {"fuente": "schema.yml > fct_revenue.route_id", "texto": "b"},
        {"fuente": "schema.yml > dim_routes.origen", "texto": "c"},
    ]
    _, fuentes = empaquetar("r", frags)
    assert len(fuentes) == len(set(fuentes))


def test_empaquetar_vacio():
    texto, fuentes = empaquetar("sin info", [])
    assert texto == "sin info"
    assert fuentes == []


def test_contrato_empaquetar_devuelve_tupla_str_lista():
    for frags in [[], [{"fuente": "x", "texto": "t"}]]:
        resultado = empaquetar("r", frags)
        assert isinstance(resultado, tuple) and len(resultado) == 2
        assert isinstance(resultado[0], str)
        assert isinstance(resultado[1], list)
        for f in resultado[1]:
            assert isinstance(f, str)
