"""Gate 3 - Calcula el puntaje con la evidencia del proyecto.

Uso (desde la raiz del repo):
    python -m src.gate3.verificar_gate3                # sin Docker ni cuota: provisional
    python -m src.gate3.verificar_gate3 --con-docker   # ademas lo que vive en contenedores
    python -m src.gate3.verificar_gate3 --real         # el servicio se prueba con Gemini (cuota)
    python -m src.gate3.verificar_gate3 --escribir     # guarda docs/gate3.md
Los contenedores se detienen (stop) al terminar; no se eliminan.
"""

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from src.gate3.rubrica_gate3 import CRITERIOS, ENTREGABLES, NO_COMPENSABLES, UMBRAL

INFORME = Path("docs/gate3.md")
TOPE_DE_UNA_FUENTE = 600
# Con --real, cada respuesta de Gemini tarda de 30 s a 7 min (medido el 17-12-2026: 28 s, 154 s y 417 s).
TOPE_POR_FUENTE = {"servicio": 1500}
COMPOSE = ["docker", "compose", "-f", "api/compose.yml"]
PY = sys.executable
IA = ["tests/rag/test_cadena.py", "tests/rag/test_fundamentacion.py", "tests/rag/test_modelo.py",
      "tests/rag/test_recuperar.py", "tests/rag/test_prompt.py", "tests/api/test_respaldo.py"]


def modulo(nombre, *args):
    return [PY, "-m", nombre, *args]


# fuente -> (orden, requiere Docker)
FUENTES = {
    "ficha": (modulo("src.ficha.verificar_ficha_completa"), False),
    "decisiones": (modulo("src.documentacion.verificar_decisiones"), False),
    "frio": (modulo("src.verificadores.probar_en_frio"), False),
    "demo": (modulo("src.gate3.ensayo_demo"), False),
    "respaldo": (modulo("src.gate3.ensayo_demo", "--comprobar"), False),
    "mitigaciones": (modulo("src.mitigaciones.verificar_mitigaciones"), False),
    "ia": (modulo("pytest", "-q", *IA), False),
    "servicio": ([PY, "api/verificar_servicio.py"], False),
    "api_md": (modulo("src.documentacion.generar_api_md", "--comprobar"), False),
    "dockerfile": ([PY, "api/verificar_dockerfile.py"], False),
    "compose": ([PY, "api/verificar_entrega.py"], False),
    "pytest": (modulo("pytest", "-q"), False),
    "matriz": (modulo("src.matriz.verificar_matriz"), False),
    "parciales": (modulo("src.verificadores.verificar_parciales"), False),
    "riesgos": (modulo("src.mitigaciones.verificar_riesgos"), False),
    "secretos": ([PY, "api/buscar_secretos.py"], False),
    "readme": (modulo("src.verificadores.verificar_readme"), False),
    "transferencia": (modulo("src.documentacion.verificar_transferencia"), False),
    "guion": (modulo("src.gate3.medir_guion"), False),
    "stack": ([PY, "api/verificar_stack.py"], True),
    "ejecucion": (modulo("src.e2e.verificar_ejecucion"), True),
    "registro": (modulo("src.e2e.verificar_registro"), True),
}
LIMITES_DEL_INFORME = [
    "Que la presentacion o el video se hayan hecho: solo se mide el guion.",
    "Que el tiempo de la demo sea el de una persona real: es una estimacion.",
    "Que el modelo real responda igual cada vez ni en el mismo tiempo: con --real el servicio tardo entre 5 y 10 minutos segun el dia.",
    "Lo que solo confirma el evaluador (ver la seccion anterior).",
    "Lo que viva en los contenedores, si el modo fue sin Docker.",
]
CUMPLIDAS = re.compile(r"(\d+) de (\d+) (?:comprobaciones|reglas|pasos)")


def entorno(real=False):
    """Todo corre en simulado y sobre el ejemplo; solo "servicio" usa Gemini con --real."""
    return {**os.environ, "PYTHONUTF8": "1", "MODO_MODELO": "real" if real else "simulado",
            "PERMITIR_RESPALDO": "0", "DBT_DOCS_DIR": "", "ENTORNO": "desarrollo"}


def leer_cifras(salida, codigo, es_pytest=False):
    """(cumplidas, total) de lo que imprime un verificador."""
    if es_pytest:
        cuentas = {c: sum(map(int, re.findall(rf"(\d+) {c}", salida)))
                   for c in ("passed", "failed", "error")}
        if sum(cuentas.values()):
            return cuentas["passed"], sum(cuentas.values())
    vistas = CUMPLIDAS.findall(salida)
    if vistas:
        cumplidas, total = map(int, vistas[-1])
        if codigo != 0 and cumplidas == total:
            total += 1  # algo fallo despues de la cuenta
        return cumplidas, total
    return (1, 1) if codigo == 0 else (0, 1)


def primera_causa(salida, codigo):
    lineas = salida.splitlines()
    for linea in lineas:
        if linea.startswith(("FALLA", "FAILED")):
            return linea.split(" ", 1)[1].strip()
    utiles = [l.strip() for l in lineas if l.strip()]
    return utiles[-1] if codigo != 0 and utiles else ""


def correr_fuente(nombre, real=False):
    orden, _ = FUENTES[nombre]
    tope = TOPE_POR_FUENTE.get(nombre, TOPE_DE_UNA_FUENTE)
    try:
        r = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=entorno(real and nombre == "servicio"),
                           timeout=tope)
    except subprocess.TimeoutExpired:
        return 0, 1, f"tardo mas de {tope} s"
    salida = r.stdout + r.stderr
    cumplidas, total = leer_cifras(salida, r.returncode, "pytest" in orden)
    causa = primera_causa(salida, r.returncode) if cumplidas != total else ""
    return cumplidas, total, causa


def puntuar(resultados):
    filas = []
    for c in CRITERIOS:
        usadas = [f for f in c["fuentes"] if f in resultados]
        if not usadas:
            filas.append((c, 0.0, "sin evidencia"))
            continue
        puntos = c["peso"] * sum(resultados[f][0] / resultados[f][1] for f in usadas) / len(usadas)
        filas.append((c, puntos,
                      ", ".join(f"{f} {resultados[f][0]}/{resultados[f][1]}" for f in usadas)))
    return filas


def no_compensables_que_fallan(resultados, omitidas=()):
    fallan = []
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue
        usadas = [f for f in nc["fuentes"] if f in resultados]
        rotas = [f for f in usadas if resultados[f][0] != resultados[f][1]]
        if rotas:
            fallan.append((nc, "falla " + ", ".join(rotas)))
        elif not usadas and not set(nc["fuentes"]) <= set(omitidas):
            fallan.append((nc, "sin evidencia"))
    return fallan


def decidir(puntaje, fallan, omitidas):
    if fallan:
        return "NO APRUEBA", "un criterio no compensable falla"
    if puntaje < UMBRAL:
        return "NO APRUEBA", f"el puntaje no llega a {UMBRAL}"
    if omitidas:
        return "PROVISIONAL", "faltan: " + ", ".join(omitidas)
    return "APRUEBA", f"puntaje de al menos {UMBRAL} y ningun no compensable falla"


def nota(puntaje):
    """Escala 1,0 a 7,0 con 60 % de exigencia."""
    if puntaje < UMBRAL:
        return 1.0 + 3.0 * puntaje / UMBRAL
    return 4.0 + 3.0 * (puntaje - UMBRAL) / (100 - UMBRAL)


def informe(modo, resultados, filas, puntaje, fallan, omitidas, veredicto):
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    huella = hashlib.sha256(json.dumps(resultados, sort_keys=True).encode()).hexdigest()[:12]
    lineas = ["# Informe del Gate 3", "",
              f"Fecha: {datetime.date.today().isoformat()}", f"Modo: {modo}",
              f"Huella de la evidencia: {huella}",
              f"Puntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})",
              f"Nota: {nota(puntaje):.1f}", f"Resultado: {veredicto[0]} ({veredicto[1]})", "",
              "## Criterios", "", "| ID | Criterio | Peso | Puntos | Evidencia |",
              "|---|---|---|---|---|"]
    lineas += [f"| {c['id']} | {c['nombre']} | {c['peso']} | {p:.1f} | {e} |" for c, p, e in filas]
    lineas += ["", "## No compensables", "", "| ID | Criterio | Estado |", "|---|---|---|"]
    for nc in NO_COMPENSABLES:
        if nc["id"] in rotos:
            estado = rotos[nc["id"]]
        elif not nc["fuentes"]:
            estado = "lo confirma el evaluador"
        elif set(nc["fuentes"]) & set(omitidas):
            estado = "pendiente"
        else:
            estado = "cumple"
        lineas.append(f"| {nc['id']} | {nc['nombre']} | {estado} |")
    lineas += ["", "## Lo que confirma el evaluador", ""]
    lineas += [f"- {nc['id']}: {nc['evaluador']}" for nc in NO_COMPENSABLES if "evaluador" in nc]
    lineas += ["", "## Entregables", "", "| Entregable | Archivos |", "|---|---|"]
    lineas += [f"| {n} | {', '.join(a)} |" for n, a in ENTREGABLES]
    lineas += ["", "## Lo que este informe no demuestra", ""]
    lineas += [f"- {limite}" for limite in LIMITES_DEL_INFORME]
    return "\n".join(lineas) + "\n"


def imprimir(marca, nombre, detalle):
    print(textwrap.fill(f"{marca} {nombre} {detalle}", 70, subsequent_indent="      "))


def compose(*args):
    return subprocess.run([*COMPOSE, *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=entorno())


def levantar():
    r = compose("up", "-d", "--build", "--wait", "--wait-timeout", "180")
    if r.returncode != 0:
        lineas = (r.stdout + r.stderr).strip().splitlines()
        imprimir("FALLA", "levantar", "-> " + (lineas[-1][:150] if lineas else "sin mensaje"))


def correr_todas(con_docker, real):
    resultados, omitidas = {}, []
    if con_docker:
        compose("stop")  # la prueba en frio y la demo necesitan el puerto 8000
    try:
        for nombre, (_, docker) in FUENTES.items():
            motivo = None
            if docker and not con_docker:
                motivo = "requiere --con-docker"
            elif nombre == "servicio" and not real:
                motivo = "requiere --real (usa Gemini)"
            if motivo:
                omitidas.append(nombre)
                imprimir("OMITE", nombre, "-> " + motivo)
                continue
            if nombre == "ejecucion":
                levantar()  # "stack" deja la solucion detenida
            cumplidas, total, causa = correr_fuente(nombre, real)
            resultados[nombre] = (cumplidas, total)
            imprimir("PASA " if cumplidas == total else "FALLA", nombre,
                     f"-> {cumplidas} de {total}" + (f": {causa}" if causa else ""))
    finally:
        if con_docker:
            compose("stop")
    return resultados, omitidas


def main(argumentos):
    sys.stdout.reconfigure(errors="replace")
    con_docker, real = "--con-docker" in argumentos, "--real" in argumentos
    faltan = [(n, [a for a in archivos if not Path(a).is_file()]) for n, archivos in ENTREGABLES]
    faltan = [(n, a) for n, a in faltan if a]
    if faltan:
        for nombre, ausentes in faltan:
            imprimir("FALTA", nombre, "-> " + ", ".join(ausentes))
        return 1
    resultados, omitidas = correr_todas(con_docker, real)
    filas = puntuar(resultados)
    puntaje = sum(p for _, p, _ in filas)
    print()
    for c, puntos, _ in filas:
        print(f"{c['id']} {c['nombre']:<40} {puntos:>4.1f} / {c['peso']}")
    print(f"\nPuntaje: {puntaje:.1f} de 100 (umbral {UMBRAL}) - nota {nota(puntaje):.1f}")
    fallan = no_compensables_que_fallan(resultados, omitidas)
    for nc, motivo in fallan:
        imprimir("FALLA", nc["id"], f"{nc['nombre']} -> {motivo}")
    veredicto = decidir(puntaje, fallan, omitidas)
    imprimir("Resultado:", veredicto[0], f"({veredicto[1]})")
    if "--escribir" in argumentos:
        modo = ("con Docker" if con_docker else "sin Docker") + (", servicio real" if real else "")
        INFORME.write_text(informe(modo, resultados, filas, puntaje, fallan, omitidas, veredicto),
                           encoding="utf-8")
        print(f"escrito {INFORME}")
    return {"APRUEBA": 0, "PROVISIONAL": 2}.get(veredicto[0], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
