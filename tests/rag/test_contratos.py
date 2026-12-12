"""Pruebas de contratos Pydantic entre componentes (Bloque 39)."""

import pytest

from src.rag.contratos import ContratoIncumplido, Fragmento, exigir


def test_fragmento_valido():
    f = Fragmento(fuente="a", texto="b")
    assert f.fuente == "a"


def test_fragmento_rechaza_campo_extra():
    with pytest.raises(Exception):
        Fragmento(fuente="a", texto="b", extra="c")


def test_exigir_lista_fragmentos_valida():
    datos = [{"fuente": "x", "texto": "y"}]
    exigir(list[Fragmento], datos, "test")


def test_exigir_tipo_incorrecto_lanza():
    with pytest.raises(ContratoIncumplido):
        exigir(str, 123, "test")


def test_exigir_str_valido():
    exigir(str, "hola", "test")
