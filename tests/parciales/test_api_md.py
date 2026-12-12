"""Bloque 45 - Pruebas del generador de docs/api.md."""

from src.documentacion import generar_api_md as g


def test_curl_de_un_get():
    assert g.curl({"metodo": "GET", "ruta": "/salud"}) == "curl -s http://127.0.0.1:8000/salud"


def test_curl_de_un_post_lleva_cabecera_y_cuerpo():
    orden = g.curl({"metodo": "POST", "ruta": "/consultas", "json": {"a": "é"}})
    assert "Content-Type: application/json" in orden
    assert "'{\"a\": \"é\"}'" in orden


def test_regla_resume_longitud_y_formato():
    assert g.regla({"minLength": 3, "maxLength": 500}) == "3 a 500 caracteres"
    assert g.regla({"maxLength": 100}) == "hasta 100 caracteres"
    assert "a-z" in g.regla({"pattern": "^[a-z]+$"})
    assert g.regla({}) == "sin restriccion"


def test_la_cobertura_se_documenta_bajo_su_plantilla():
    assert g.ruta_de("/modelos/dim_routes/cobertura") == "/modelos/{nombre_modelo}/cobertura"
    assert g.ruta_de("/salud") == "/salud"


def test_comprobar_detecta_un_documento_viejo(tmp_path, monkeypatch):
    viejo = tmp_path / "api.md"
    viejo.write_text("# otra cosa", encoding="utf-8")
    monkeypatch.setattr(g, "SALIDA", viejo)
    assert g.main(["--comprobar"]) == 1


def test_comprobar_acepta_el_documento_nuevo(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "SALIDA", tmp_path / "api.md")
    assert g.main([]) == 0
    assert g.main(["--comprobar"]) == 0


def test_todas_las_operaciones_tienen_ejemplos():
    assert g.sin_ejemplos(g.app.openapi()) == []


def test_una_operacion_sin_ejemplos_se_nombra(monkeypatch):
    monkeypatch.setattr(g, "EJEMPLOS", g.EJEMPLOS[:1])
    assert "POST /consultas" in g.sin_ejemplos(g.app.openapi())
