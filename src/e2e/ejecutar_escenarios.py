"""Bloque 40 · Ejecuta los escenarios de extremo a extremo contra la solución levantada.

Recorre el mismo camino que un usuario: interfaz (8080) -> API (8000) -> cadena.
Usa el modelo simulado: si la API no informa "simulado", se detiene para no gastar cuota.

Uso (desde la raíz del repo):
    python -m src.e2e.ejecutar_escenarios [--destino interfaz|api] [--dos-veces]
                                      [--guardar] [--permitir-real]
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx2

from src.e2e.escenarios import ESCENARIOS

DESTINOS = {
    "interfaz": "http://127.0.0.1:8080",
    "api": "http://127.0.0.1:8000",
}
TIMEOUT = 10
CARPETA_RESULTADOS = Path("docs/resultados")


def enviar(base, pregunta, destino):
    """Hace la petición respetando el contrato de cada punto de entrada."""
    if destino == "interfaz":
        return httpx2.get(
            base + "/preguntar", params={"texto": pregunta}, timeout=TIMEOUT
        )
    return httpx2.post(
        base + "/consultas", json={"pregunta": pregunta}, timeout=TIMEOUT
    )


def evaluar(escenario, respuesta):
    """Devuelve los motivos por los que no se cumple (lista vacía: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(
            f"estado {respuesta.status_code}, se esperaba {escenario['estado']}"
        )
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    if "fuentes" in escenario:
        try:
            fuentes = respuesta.json().get("fuentes")
        except (ValueError, AttributeError):
            fuentes = None
        if fuentes != escenario["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {escenario['fuentes']}")
    return motivos


def correr(destino="interfaz"):
    """Ejecuta todos los escenarios; devuelve un resultado por cada uno. No se detiene ante fallos."""
    base = DESTINOS[destino]
    resultados = []
    for e in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, e["pregunta"], destino)
            motivos = evaluar(e, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo = 0, ""
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append(
            {
                "id": e["id"],
                "categoria": e["categoria"],
                "estado": estado,
                "ms": ms,
                "motivos": motivos,
                "cuerpo": cuerpo,
                "descripcion": e["descripcion"],
            }
        )
    return resultados


def imprimir(resultados):
    """Una línea por escenario y el resumen. Nunca imprime el cuerpo de la respuesta."""
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(
            f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} "
            f"{r['ms']:>4} ms  {r['descripcion']}"
        )
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(f"\n{cumplidos} de {len(resultados)} escenarios cumplidos")
    return cumplidos == len(resultados)


def firma(resultados):
    """Lo que debe repetirse igual entre corridas: estado y motivos (los ms varían)."""
    return [(r["id"], r["estado"], tuple(r["motivos"])) for r in resultados]


def modo_de_la_api():
    """Valor de "modelo" en /salud de la API, o None si no responde con un JSON válido."""
    try:
        r = httpx2.get(DESTINOS["api"] + "/salud", timeout=5)
        return r.json().get("modelo")
    except (httpx2.HTTPError, ValueError, AttributeError):
        return None


def guardar(resultados, destino, modo):
    """Guarda la evidencia de la corrida, sin los cuerpos de las respuestas."""
    CARPETA_RESULTADOS.mkdir(parents=True, exist_ok=True)
    ahora = datetime.now()
    ruta = CARPETA_RESULTADOS / f"e2e_{ahora:%Y%m%d_%H%M%S}.json"
    datos = {
        "fecha": ahora.isoformat(timespec="seconds"),
        "destino": destino,
        "modelo": modo,
        "cumplidos": sum(1 for r in resultados if not r["motivos"]),
        "total": len(resultados),
        "resultados": [
            {k: r[k] for k in ("id", "categoria", "estado", "ms", "motivos")}
            for r in resultados
        ],
    }
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


if __name__ == "__main__":
    destino = "interfaz"
    if "--destino" in sys.argv:
        destino = sys.argv[sys.argv.index("--destino") + 1]
    if destino not in DESTINOS:
        print(f"destino desconocido {destino!r}: usa interfaz o api")
        sys.exit(2)

    modo = modo_de_la_api()
    if modo not in ("simulado", None) and "--permitir-real" not in sys.argv:
        print(f"La API informa modelo={modo!r}, no 'simulado': cada escenario llamaria a Gemini.")
        print("Levanta en modo simulado:")
        print("  MODO_MODELO=simulado docker compose -f api/compose.yml up -d --build --wait")
        print("o agrega --permitir-real si de verdad quieres usar el modelo real.")
        sys.exit(2)
    print(f"Modelo de la API: {modo or 'sin respuesta'} | destino: {destino}\n")

    primera = correr(destino)
    todo_bien = imprimir(primera)
    if "--guardar" in sys.argv:
        print(f"Evidencia guardada en {guardar(primera, destino, modo)}")
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr(destino))
        print("Segunda corrida: " + ("mismos resultados" if igual else "RESULTADOS DISTINTOS"))
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
