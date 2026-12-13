from src.gate3 import ensayo_demo as e


def test_estado_distinto_texto_ausente_o_lentitud_fallan():
    paso = e.PASOS[1]
    assert e.evaluar(paso, 200, "schema.yml", 0.1)[0]
    assert not e.evaluar(paso, 500, "schema.yml", 0.1)[0]
    assert not e.evaluar(paso, 200, "otra cosa", 0.1)[0]
    assert not e.evaluar(paso, 200, "schema.yml", 3.0)[0]


def test_inventar_una_respuesta_falla():
    assert not e.evaluar(e.PASOS[5], 200, "El SLA es de 4 horas.", 0.1)[0]
    assert e.evaluar(e.PASOS[5], 200, "El contexto no alcanza para responder.", 0.1)[0]


def test_si_el_servicio_no_arranca_ningun_paso_pasa():
    resultados = e.ensayar({"con_modelo": None, "sin_modelo": None})[0]
    assert len(resultados) == len(e.PASOS)
    assert not any(ok for _, _, ok, _ in resultados)


def test_hablar_de_mas_no_cabe():
    assert not e.tiempo(habla=70, servicio=0.0)[0]
    assert e.tiempo(habla=40, servicio=0.0)[0]
