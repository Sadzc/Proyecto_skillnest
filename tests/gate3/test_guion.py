"""Cada prueba toma el guion real, le provoca un fallo y comprueba que el medidor lo nombra."""

import re

from src.gate3 import medir_guion as m

TEXTO = m.GUION.read_text(encoding="utf-8")
DICE = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))


def test_el_guion_cumple_las_reglas_baratas():
    for regla in (m.secciones_y_tiempo, m.palabras_por_seccion, m.identificadores,
                  m.riesgos_mayores, m.diapositivas, m.pendientes_y_secretos):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_una_seccion_que_no_cabe_falla():
    largo = TEXTO.replace("## 2. Arquitectura", "Relleno. " * 130 + "\n\n## 2. Arquitectura")
    ok, evidencia = m.palabras_por_seccion(largo)
    assert not ok and "problema" in evidencia


def test_omitir_un_riesgo_mayor_falla():
    ok, evidencia = m.riesgos_mayores(TEXTO.replace("R-06", "R-02"))
    assert not ok and "R-06" in evidencia


def test_un_identificador_inventado_falla():
    ok, evidencia = m.identificadores(TEXTO.replace("D-06", "D-99"))
    assert not ok and "D-99" in evidencia


def test_una_cifra_vieja_falla(monkeypatch):
    # sin ejecutar pytest dentro de pytest
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE + 1)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok and f"dice {DICE} pruebas" in evidencia


def test_un_guion_sin_cifras_no_pasa_en_vacio():
    ok, _ = m.cifras("Un guion sin numeros.")
    assert not ok


def test_un_paso_distinto_al_de_la_demo_falla():
    ok, evidencia = m.demo_coincide(TEXTO.replace("PASO-3 La cobertura", "PASO-3 El pedido"))
    assert not ok and "PASO-3" in evidencia
