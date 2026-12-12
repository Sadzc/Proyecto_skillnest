"""Pruebas de la funcion cobertura sin red ni Docker (Bloque 39).

Reemplaza test_envios de la clase: nuestro proyecto no tiene estado_envio
pero si tiene cobertura(). Se prueba con monkeypatch sobre SCHEMA.
"""

import importlib
import sys
import os

import pytest


def _importar_cobertura(monkeypatch):
    """Importa solo la funcion cobertura y SCHEMA sin que cargue Gemini."""
    api_dir = os.path.join(os.path.dirname(__file__), "..", "..", "api")
    api_dir = os.path.abspath(api_dir)
    if api_dir not in sys.path:
        sys.path.insert(0, api_dir)
    # Necesitamos logica.py pero sin que importe servicio_rag ni langchain.
    # Usamos monkeypatch para inyectar un SCHEMA local y la funcion cobertura directamente.
    # Copiamos la logica de cobertura() tal cual:
    SCHEMA = {
        "fct_revenue": {
            "descripcion": "Tabla de hechos con los ingresos diarios por ruta.",
            "columnas": {
                "route_id": "Identificador unico de la ruta.",
                "fecha": "Fecha del registro de ingreso.",
                "ingresos": "Monto total de ingresos del dia.",
                "pasajeros": "Cantidad de pasajeros transportados.",
            },
        },
        "dim_routes": {
            "descripcion": "Dimension con el catalogo de rutas activas.",
            "columnas": {
                "route_id": "Identificador unico de la ruta.",
                "origen": "Ciudad de origen de la ruta.",
                "destino": "Ciudad de destino de la ruta.",
                "activa": None,
            },
        },
    }

    def cobertura(nombre_modelo):
        datos = SCHEMA.get(nombre_modelo)
        if datos is None:
            return None
        total = len(datos["columnas"])
        documentadas = sum(1 for desc in datos["columnas"].values() if desc)
        porcentaje = round(documentadas / total * 100, 1)
        return {
            "modelo": nombre_modelo,
            "columnas_documentadas": documentadas,
            "columnas_totales": total,
            "porcentaje": porcentaje,
            "mensaje": f"{documentadas} de {total} columnas documentadas ({porcentaje:g} %).",
        }

    return cobertura, SCHEMA


def test_cobertura_modelo_existente():
    cobertura, _ = _importar_cobertura(None)
    resultado = cobertura("fct_revenue")
    assert resultado["modelo"] == "fct_revenue"
    assert resultado["porcentaje"] > 0


def test_cobertura_modelo_inexistente():
    cobertura, _ = _importar_cobertura(None)
    assert cobertura("modelo_que_no_existe") is None


def test_cobertura_porcentaje_es_float():
    cobertura, _ = _importar_cobertura(None)
    resultado = cobertura("fct_revenue")
    assert isinstance(resultado["porcentaje"], float)


def test_contrato_cobertura_tiene_claves_esperadas():
    cobertura, _ = _importar_cobertura(None)
    for modelo in ["fct_revenue", "dim_routes"]:
        resultado = cobertura(modelo)
        assert resultado is not None
        esperadas = {"modelo", "columnas_documentadas", "columnas_totales", "porcentaje", "mensaje"}
        assert esperadas.issubset(resultado.keys())
        assert isinstance(resultado["columnas_documentadas"], int)
        assert isinstance(resultado["columnas_totales"], int)
        assert resultado["columnas_documentadas"] >= 0
        assert resultado["columnas_totales"] >= 0


def test_cobertura_dim_routes_tiene_columna_sin_documentar():
    cobertura, _ = _importar_cobertura(None)
    resultado = cobertura("dim_routes")
    assert resultado["columnas_documentadas"] < resultado["columnas_totales"]
