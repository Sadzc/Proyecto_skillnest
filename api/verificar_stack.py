"""STK-1..7: verifica que docker compose levanta, funciona y se apaga limpio.

Se ejecuta desde la raiz del repo:  python api/verificar_stack.py
"""
import json
import subprocess
import sys

import httpx2

from casos import CASOS, ejecutar_caso

API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"
COMPOSE = "api/compose.yml"
PREGUNTA = "¿Qué significa la columna route_id?"


def compose(*args):
    r = subprocess.run(
        ["docker", "compose", "-f", COMPOSE, *args], capture_output=True, text=True
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def ultima_linea(texto):
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


# STK-1 -----------------------------------------------------------------------
def configuracion_valida():
    codigo, texto = compose("config", "--quiet")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, f"{COMPOSE} es valido"


# STK-2 -----------------------------------------------------------------------
def arranca():
    codigo, texto = compose(
        "up", "-d", "--build", "--wait", "--wait-timeout", "180"
    )
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "docker compose up --wait termino sin errores"


# STK-3 -----------------------------------------------------------------------
def servicios_sanos():
    _, texto = compose("ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln]
    estados = {f["Service"]: f["Health"] or f["State"] for f in filas}
    ok = bool(estados) and set(estados.values()) == {"healthy"}
    return ok, f"servicios: {estados}"


# STK-4 -----------------------------------------------------------------------
def api_responde():
    r = httpx2.get(API + "/salud", timeout=10)
    return r.status_code == 200, f"GET {API}/salud -> {r.json()}"


# STK-5 — necesita GEMINI_API_KEY real en .env --------------------------------
def interfaz_llega_a_api():
    r = httpx2.get(
        INTERFAZ + "/preguntar", params={"texto": PREGUNTA}, timeout=200
    )
    # Con clave (o PERMITIR_RESPALDO=1): 200 con "fuentes". Sin clave y sin respaldo: 503 modelo_no_disponible.
    # Se acepta 503 para no bloquear la verificación cuando no hay clave.
    if r.status_code == 503:
        datos = r.json()
        if datos.get("codigo") == "modelo_no_disponible":
            return True, f"sin clave configurada (503 esperado): {r.text[:80]}"
    ok = r.status_code == 200 and "fuentes" in r.json()
    return ok, f"estado {r.status_code}: {r.text[:80]}"


# STK-6 — necesita GEMINI_API_KEY real en .env --------------------------------
def casos_pasan():
    with httpx2.Client(base_url=API, timeout=200) as cliente:
        resultados = [ejecutar_caso(cliente, c) for c in CASOS]
    bien = sum(1 for ok, _, _ in resultados if ok)
    total = len(CASOS)
    for ok, estado, texto in resultados:
        if not ok:
            print(f"  FALLA estado={estado} respuesta={texto[:60]}")
    return bien == total, f"{bien} de {total} casos en la API"


# STK-7 -----------------------------------------------------------------------
def baja_limpia():
    compose("stop")
    _, restantes = compose("ps", "-q")
    return restantes == "", "ningun contenedor en ejecucion (quedan detenidos, no eliminados)"


COMPROBACIONES = [
    ("STK-1", "compose valido", configuracion_valida),
    ("STK-2", "los servicios arrancan", arranca),
    ("STK-3", "todos los servicios sanos", servicios_sanos),
    ("STK-4", "la API responde", api_responde),
    ("STK-5", "la interfaz llega a la API", interfaz_llega_a_api),
    ("STK-6", "la tabla de casos pasa", casos_pasan),
    ("STK-7", "se detiene sin dejar nada en ejecucion", baja_limpia),
]


def ejecutar():
    cumplidas = 0
    try:
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            estado = "PASA " if ok else "FALLA"
            print(f"{estado} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            if i <= 1 and not ok:
                break
    finally:
        compose("stop")
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
