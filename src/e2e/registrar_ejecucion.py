"""Bloque 41 · Genera el registro de ejecución de la solución levantada (docs/registros/registro_ejecucion.md).

Reescribe solo la zona automática del archivo en cada corrida; la zona manual, debajo, nunca se toca.
Usa el modelo simulado: si la API no informa "simulado", se detiene para no gastar cuota.
"""

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx2

import src.e2e.ejecutar_escenarios as ee
from api.buscar_secretos import ASIGNACION, CLAVE_GOOGLE

REGISTRO = Path("docs/registros/registro_ejecucion.md")
BITACORA = Path("docs/operacion/bitacora_ajustes.md")
COMPOSE = ("docker", "compose", "-f", "api/compose.yml")
MARCA_INICIO = "<!-- AUTO:INICIO -->"
MARCA_FIN = "<!-- AUTO:FIN -->"

ZONA_MANUAL = """## Qué se observó

[COMPLETAR]

## Qué no se probó

[COMPLETAR]

## Siguiente paso

[COMPLETAR]
"""

COMPONENTES = [
    ("Interfaz web", "real", "contenedor interfaz (interfaz-clase)"),
    ("API", "real", "contenedor servicio-web (api-clase)"),
    ("Datos del DWH", "simulado", "SCHEMA de api/logica.py y fragmentos de src/rag/cadena_simulada.py"),
]


def comando(*args):
    """Corre un comando y devuelve (returncode, stdout+stderr)."""
    r = subprocess.run(args, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def commit_del_codigo():
    """Hash corto y si hay cambios sin confirmar en el código (no en el propio registro ni la evidencia)."""
    codigo, salida = comando(
        "git", "rev-parse", "--short", "HEAD",
    )
    if codigo != 0:
        return "sin repositorio git"
    hash_corto = salida.strip()
    _, estado = comando(
        "git", "status", "--porcelain",
        "--", ".",
        ":!docs/registros/registro_ejecucion.md",
        ":!logs/rag_logs.jsonl",
        ":!logs/consultas.jsonl",
        ":!docs/resultados/",
    )
    sucio = "con cambios sin confirmar" if estado.strip() else "sin cambios"
    return f"{hash_corto} ({sucio})"


def imagenes():
    """Imagen y estado de cada contenedor de la composición, separados por coma."""
    codigo, salida = comando(*COMPOSE, "ps", "--format", "json")
    if codigo != 0 or not salida.strip():
        return "sin contenedores"
    texto = salida.strip()
    try:
        contenedores = json.loads(texto)
        if isinstance(contenedores, dict):
            contenedores = [contenedores]
    except ValueError:
        contenedores = [json.loads(linea) for linea in texto.splitlines() if linea.strip()]
    partes = []
    for c in contenedores:
        estado = c.get("Health") or c.get("State") or "sin estado"
        partes.append(f"{c.get('Image', 'sin imagen')} ({estado})")
    return ", ".join(partes) if partes else "sin contenedores"


def pruebas():
    """Corre pytest y devuelve (passed, failed, skipped)."""
    _, salida = comando(sys.executable, "-m", "pytest", "-q")
    passed = failed = skipped = 0
    m = re.search(r"(\d+) passed", salida)
    if m:
        passed = int(m.group(1))
    m = re.search(r"(\d+) failed", salida)
    if m:
        failed = int(m.group(1))
    m = re.search(r"(\d+) skipped", salida)
    if m:
        skipped = int(m.group(1))
    return passed, failed, skipped


def iteraciones():
    """Filas de iteración en la bitácora y cuántas se conservaron."""
    if not BITACORA.exists():
        return 0, 0
    total = conservadas = 0
    for linea in BITACORA.read_text(encoding="utf-8").splitlines():
        if re.match(r"\| \d", linea):
            total += 1
            if "| conservar |" in linea:
                conservadas += 1
    return total, conservadas


def modelo_activo_de_la_api():
    """Bloque 41 · "modelo_activo" de /salud (simulado, real, respaldo o ninguno); None si no responde."""
    try:
        r = httpx2.get(ee.DESTINOS["api"] + "/salud", timeout=5)
        return r.json().get("modelo_activo")
    except (httpx2.HTTPError, ValueError, AttributeError):
        return None


DESCRIPCION_MODELO = {
    "simulado": "ModeloSimulado, sin red ni clave",
    "respaldo": "cadena simulada de src/rag/cadena_simulada.py, porque el modelo real no está disponible",
    "real": "Gemini (MODELO_LLM)",
}


def filas_componentes(modelo_activo):
    filas = list(COMPONENTES)
    if modelo_activo == "real":
        filas.append(("Recuperación", "real", "Chroma (src/indexar_corpus.py)"))
    else:
        filas.append(("Recuperación", "simulado", "palabras clave en src/rag/cadena_simulada.py"))
    tipo_modelo = modelo_activo or "ninguno"
    fuente_modelo = DESCRIPCION_MODELO.get(tipo_modelo, "ningún modelo disponible")
    filas.append(("Modelo", tipo_modelo, fuente_modelo))
    return filas


def zona_automatica():
    """Arma el texto entre las marcas automáticas, con cifras de esta corrida (no de corridas previas)."""
    modelo_activo = modelo_activo_de_la_api()
    resultados = ee.correr("interfaz")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    passed, failed, skipped = pruebas()
    total_iter, conservadas = iteraciones()

    lineas = [MARCA_INICIO, ""]
    lineas += [
        "| Fecha UTC | Commit del código | Python | Imágenes |",
        "|---|---|---|---|",
        f"| {datetime.now(timezone.utc).isoformat(timespec='seconds')} "
        f"| {commit_del_codigo()} | {sys.version.split()[0]} | {imagenes()} |",
        "",
        "| Componente | Tipo | Fuente |",
        "|---|---|---|",
    ]
    for nombre, tipo, fuente in filas_componentes(modelo_activo):
        lineas.append(f"| {nombre} | {tipo} | {fuente} |")
    lineas += [
        "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos (por la interfaz).",
        f"- Pruebas automáticas: {passed} pasan, {failed} fallan.",
        f"- Ajustes: {total_iter} iteraciones, {conservadas} conservadas (ver docs/operacion/bitacora_ajustes.md).",
        "",
        "| Escenario | Categoría | Resultado |",
        "|---|---|---|",
    ]
    for r in resultados:
        resultado = "pasa" if not r["motivos"] else "; ".join(r["motivos"])
        lineas.append(f"| {r['id']} | {r['categoria']} | {resultado} |")
    lineas += ["", MARCA_FIN]
    return "\n".join(lineas)


def armar(zona, previo):
    """Reemplaza solo lo que hay entre las marcas; si no existen ambas, crea el archivo entero."""
    if previo and MARCA_INICIO in previo and MARCA_FIN in previo:
        patron = re.compile(
            re.escape(MARCA_INICIO) + r".*?" + re.escape(MARCA_FIN), re.DOTALL
        )
        return patron.sub(zona, previo, count=1)
    manual = previo if previo else ZONA_MANUAL
    return zona + "\n\n" + manual


def main():
    argv = sys.argv[1:]
    try:
        httpx2.get(ee.DESTINOS["interfaz"] + "/salud", timeout=5)
    except httpx2.HTTPError:
        print("La solución no responde: docker compose -f api/compose.yml up -d --wait")
        return 1

    modo = modelo_activo_de_la_api()
    if modo not in ("simulado", "respaldo") and "--permitir-real" not in argv:
        print(f"La API informa modelo_activo={modo!r}, no 'simulado' ni 'respaldo': cada escenario llamaria a Gemini.")
        print("Levanta en modo simulado:")
        print("  MODO_MODELO=simulado docker compose -f api/compose.yml up -d --build --wait")
        print("o agrega --permitir-real si de verdad quieres usar el modelo real.")
        return 1

    zona = zona_automatica()
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else None
    texto = armar(zona, previo)

    if CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto):
        print("El registro contiene algo con forma de secreto: no se escribe.")
        return 1

    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro actualizado en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
