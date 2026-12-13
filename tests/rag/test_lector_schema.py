"""Lector de la documentación dbt: sin red ni clave."""

import pytest

from src.rag.lector_schema import construir_corpus, leer_modelos

YAML = """
version: 2
models:
  - name: fct_ventas
    description: Ventas por día.
    columns:
      - name: venta_id
        description: Identificador de la venta.
      - name: canal
"""


def test_lee_modelos_y_columnas_sin_documentar(tmp_path):
    (tmp_path / "ventas.yml").write_text(YAML, encoding="utf-8")
    columnas = leer_modelos(tmp_path)["fct_ventas"]["columnas"]
    assert columnas == {"venta_id": "Identificador de la venta.", "canal": None}


def test_corpus_cita_el_archivo_y_avisa_lo_que_falta(tmp_path):
    (tmp_path / "ventas.yml").write_text(YAML, encoding="utf-8")
    corpus = construir_corpus(leer_modelos(tmp_path))
    assert len(corpus) == 3
    assert {e["fuente"] for e in corpus} == {"ventas.yml"}
    assert "no tiene descripción" in corpus[-1]["texto"]


def test_carpeta_sin_modelos_falla_con_mensaje(tmp_path):
    with pytest.raises(ValueError):
        leer_modelos(tmp_path)


def test_descripcion_compartida_no_duplica_fragmentos(tmp_path):
    texto = "La columna a en m y la columna b en m forman un par."
    (tmp_path / "m.yml").write_text(
        f"models:\n  - name: m\n    columns:\n      - name: a\n        description: {texto}\n"
        f"      - name: b\n        description: {texto}\n", encoding="utf-8")
    assert len(construir_corpus(leer_modelos(tmp_path))) == 2
    assert len(leer_modelos(tmp_path)["m"]["columnas"]) == 2
