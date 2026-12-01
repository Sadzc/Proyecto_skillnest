"""Bloque 35 · Verifica el servicio contra los criterios de la ficha (CA-01 a CA-05) y su documentación.

Gasta 2 consultas reales a Gemini (CA-01/CA-02 comparten la misma respuesta) + 2 de embeddings.
"""

import re
import unicodedata

from fastapi.testclient import TestClient

from main import app

cliente = TestClient(app)
PREGUNTA = "¿Qué significa la columna route_id?"
PREGUNTA_SIN_COBERTURA = "¿Cuál es el margen de ganancia por ruta?"
_cache = {}


def consultar(pregunta):
    """Una sola llamada por pregunta, para no gastar cuota de Gemini repitiendo."""
    if pregunta not in _cache:
        _cache[pregunta] = cliente.post("/consultas", json={"pregunta": pregunta})
    return _cache[pregunta]


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").lower()


def esquema():
    return cliente.get("/openapi.json").json()


def docs_navegables():
    r = cliente.get("/docs")
    if r.status_code != 200:
        return False, f"/docs responde {r.status_code}"
    return True, f"rutas documentadas: {sorted(esquema()['paths'])}"


def campos_documentados():
    esquemas = esquema()["components"]["schemas"]
    sin = [
        f"{nombre}.{campo}"
        for nombre in ("Consulta", "Respuesta", "Cobertura")
        for campo, datos in esquemas[nombre]["properties"].items()
        if "description" not in datos
    ]
    if sin:
        return False, f"sin descripcion: {sin}"
    return True, "todos los campos tienen descripcion"


def ca_01():
    r = consultar(PREGUNTA)
    campos = sorted(r.json())
    ok = r.status_code == 200 and {"respuesta", "fuentes"} <= set(campos)
    return ok, f"estado {r.status_code}, campos {campos}"


def ca_02():
    fuentes = consultar(PREGUNTA).json()["fuentes"]
    ok = any(f.startswith("schema.yml") for f in fuentes)
    return ok, f"fuentes: {fuentes}"


def ca_03():
    texto = normalizar(consultar(PREGUNTA_SIN_COBERTURA).json()["respuesta"])
    marcas = ("no tengo informacion", "no hay informacion", "no contiene", "no se menciona",
              "no incluye", "no alcanza", "no proporciona", "no dispongo", "no es posible")
    dice_que_no_sabe = any(m in texto for m in marcas)
    entrega_valor = bool(re.search(r"\d+(?:[.,]\d+)?\s*%|\$\s*\d", texto))
    ok = dice_que_no_sabe and not entrega_valor
    return ok, f"dice que no sabe: {dice_que_no_sabe}, entrega valor: {entrega_valor}"


def ca_04():
    datos = cliente.get("/modelos/dim_routes/cobertura").json()
    ok = (datos["columnas_documentadas"], datos["columnas_totales"], datos["porcentaje"]) == (3, 4, 75.0)
    return ok, datos["mensaje"]


def ca_05():
    r = cliente.get("/modelos/fct_ventas/cobertura")
    datos = r.json()
    ok = r.status_code == 404 and "porcentaje" not in datos
    return ok, f"estado {r.status_code}: {datos['mensaje']}"


COMPROBACIONES = [
    ("DOC-1", "documentacion en /docs", docs_navegables),
    ("DOC-2", "campos documentados", campos_documentados),
    ("CA-01", "respuesta con respuesta y fuentes", ca_01),
    ("CA-02", "alguna fuente empieza con schema.yml", ca_02),
    ("CA-03", "margen por ruta: no inventa", ca_03),
    ("CA-04", "cobertura dim_routes 3 de 4 (75 %)", ca_04),
    ("CA-05", "modelo inexistente: 404 sin porcentaje", ca_05),
]


def ejecutar(comprobaciones):
    cumplidas = 0
    for id_, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok = False
            evidencia = f"error: {type(error).__name__}({error})"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return cumplidas == len(comprobaciones)


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)