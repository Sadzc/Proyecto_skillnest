from src.gate3 import verificar_gate3 as g


def perfectos():
    return {fuente: (5, 5) for fuente in g.FUENTES}


def test_los_pesos_suman_cien_y_cada_fuente_tiene_orden():
    assert sum(c["peso"] for c in g.CRITERIOS) == 100
    assert {f for c in g.CRITERIOS for f in c["fuentes"]} == set(g.FUENTES)


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["readme"] = (4, 8)
    puntos = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert puntos["C7"] == 5 * (0.5 + 1) / 2 and puntos["C1"] == 10


def test_un_secreto_no_se_compensa():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert g.decidir(95.0, fallan, [])[0] == "NO APRUEBA"


def test_lo_omitido_deja_provisional_y_no_aprueba():
    resultados = perfectos()
    del resultados["servicio"]
    fallan = g.no_compensables_que_fallan(resultados, ["servicio"])
    assert not fallan
    assert g.decidir(90.0, fallan, ["servicio"])[0] == "PROVISIONAL"
