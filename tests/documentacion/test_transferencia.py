"""Bloque 45 - Pruebas de las funciones de la prueba de transferencia.

Usan datos inventados solo dentro de la prueba; el registro real vive en transferencia.py.
"""

from src.documentacion import registrar_transferencia as reg
from src.documentacion import transferencia as t
from src.documentacion import verificar_transferencia as v

PASADA = {"numero": 1, "minutos": 30, "preguntas_al_autor": 1, "llego_a_respuesta": True}
OBSERVACION = {"id": "T-01", "pasada": 1, "momento": "usar la API", "que_paso": "x",
               "pregunto": True, "causa": "producto", "arreglo": "x", "estado": "declarada",
               "ref": "LIM-02"}


def test_la_meta_exige_tiempo_y_cero_preguntas():
    buena = {**PASADA, "preguntas_al_autor": 0}
    assert reg.cumple(buena)
    assert not reg.cumple({**buena, "minutos": 31})
    assert not reg.cumple({**buena, "preguntas_al_autor": 1})
    assert not reg.cumple({**buena, "llego_a_respuesta": False})


def test_las_preguntas_de_cada_pasada_coinciden(monkeypatch):
    monkeypatch.setattr(t, "PASADAS", [PASADA])
    monkeypatch.setattr(t, "OBSERVACIONES", [OBSERVACION])
    assert v.preguntas_coherentes()[0]


def test_una_pregunta_de_mas_se_detecta(monkeypatch):
    monkeypatch.setattr(t, "PASADAS", [{**PASADA, "preguntas_al_autor": 5}])
    monkeypatch.setattr(t, "OBSERVACIONES", [OBSERVACION])
    ok, evidencia = v.preguntas_coherentes()
    assert not ok and "pasada 1" in evidencia


def test_un_producto_sin_limitacion_no_pasa(monkeypatch):
    monkeypatch.setattr(t, "PASADAS", [PASADA])
    monkeypatch.setattr(t, "OBSERVACIONES", [{**OBSERVACION, "ref": "pendiente"}])
    ok, evidencia = v.productos_declarados()
    assert not ok and "T-01" in evidencia


def test_la_huella_cambia_si_cambia_una_observacion(monkeypatch):
    antes = reg.huella()
    monkeypatch.setattr(t, "OBSERVACIONES", [OBSERVACION])
    assert reg.huella() != antes
