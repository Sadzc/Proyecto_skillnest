"""Pruebas parciales del componente recuperar (Bloque 39)."""

from src.rag.cadena_simulada import recuperar


def test_pregunta_conocida_devuelve_fragmentos():
    resultado = recuperar("¿Que significa route_id?")
    assert len(resultado) > 0


def test_pregunta_desconocida_devuelve_vacio():
    resultado = recuperar("xyz nada que ver")
    assert resultado == []


def test_no_distingue_mayusculas():
    r1 = recuperar("route_id")
    r2 = recuperar("ROUTE_ID")
    assert len(r1) == len(r2)


def test_contrato_cada_fragmento_tiene_fuente_y_texto():
    for entrada in ["route_id", "origen", "pasajero", "xyz"]:
        for f in recuperar(entrada):
            assert isinstance(f, dict)
            assert "fuente" in f and isinstance(f["fuente"], str)
            assert "texto" in f and isinstance(f["texto"], str)
            assert len(f) == 2


def test_dia_con_tilde_trae_la_fecha():
    textos = [f["texto"] for f in recuperar("¿Qué día se registró?")]
    assert textos == ["Fecha del registro de ingreso."]


def test_ciudad_de_destino_no_trae_el_origen():
    textos = [f["texto"] for f in recuperar("¿Cuál es la ciudad de destino?")]
    assert textos == ["Ciudad de destino de la ruta."]


def test_personas_trae_pasajeros():
    textos = [f["texto"] for f in recuperar("¿Cuántas personas viajaron?")]
    assert textos == ["Cantidad de pasajeros transportados."]


def test_tilde_como_signo_suelto_se_trata_como_tilde():
    suelta = "¿Qué día se registró?"
    unida = "¿Qué día se registró?"
    assert recuperar(suelta) == recuperar(unida) != []
