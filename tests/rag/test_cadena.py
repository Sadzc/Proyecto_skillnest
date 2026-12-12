"""Pruebas de integracion par y cadena completa (Bloque 39)."""

from src.rag.cadena_simulada import (
    ejecutar,
    recuperar,
    construir_prompt,
    empaquetar,
    ModeloSimulado,
    ModeloEspia,
)


def test_recuperar_y_prompt():
    frags = recuperar("route_id")
    prompt = construir_prompt("route_id", frags)
    assert "route_id" in prompt
    assert len(frags) > 0


def test_generar_y_empaquetar():
    modelo = ModeloSimulado()
    frags = [{"fuente": "x", "texto": "dato de prueba"}]
    prompt = construir_prompt("q", frags)
    texto = modelo.generar(prompt)
    resultado = empaquetar(texto, frags)
    assert resultado[0] == "dato de prueba"


def test_ejecutar_pregunta_conocida():
    texto, fuentes = ejecutar("¿Que significa route_id?")
    assert len(texto) > 0
    assert len(fuentes) > 0


def test_ejecutar_con_espia():
    espia = ModeloEspia()
    texto, fuentes = ejecutar("route_id", modelo=espia)
    assert len(espia.prompts) == 1
    assert "route_id" in espia.prompts[0]


def test_ejecutar_pregunta_desconocida():
    texto, fuentes = ejecutar("xyz nada")
    assert "No encuentro" in texto
    assert fuentes == []


def test_una_pregunta_compuesta_recibe_las_dos_respuestas():
    texto, fuentes = ejecutar("¿Qué significan origen y destino?")
    assert "Ciudad de origen" in texto
    assert "Ciudad de destino" in texto
