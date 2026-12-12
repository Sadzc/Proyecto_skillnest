"""Bloque 44 · Sigue el README sobre un clon limpio (FRIO-1 a FRIO-5). No usa clave ni Docker.

Uso (desde la raíz del repo, con todo guardado en git y el puerto 8000 libre):
    python -m src.verificadores.probar_en_frio
Solo lo que está en un commit llega al clon.
"""

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.request
from pathlib import Path

from src.verificadores.verificar_readme import README, cuerpo_de

WINDOWS = os.name == "nt"
PUERTO = 8000
PREGUNTA = "¿Qué significa la columna route_id?"
VARIABLE = re.compile(r"^([A-Z][A-Z0-9_]*)=(\S+) +")


def lineas_de_codigo(texto, clave, contiene=None):
    """Líneas del primer bloque de la sección `clave` (que contenga `contiene`)."""
    for bloque in cuerpo_de(texto, clave).split("```")[1::2]:
        lineas = [ln.strip() for ln in bloque.splitlines()[1:]]
        lineas = [ln for ln in lineas if ln and not ln.startswith("#")]
        if contiene is None or any(contiene in ln for ln in lineas):
            return lineas
    return []


def separar_variables(orden, entorno):
    """Pasa 'VAR=valor comando' a (comando, entorno con VAR)."""
    entorno = dict(entorno)
    while m := VARIABLE.match(orden):
        entorno[m.group(1)] = m.group(2)
        orden = orden[m.end():]
    return orden, entorno


def ejecutar(orden, carpeta, entorno):
    r = subprocess.run(orden, shell=True, cwd=carpeta, env=entorno, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    salida = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()]
    return r.returncode, (salida[-1][:110] if salida else "")


def detener(proceso):
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proceso.pid)], capture_output=True)
    else:
        proceso.terminate()
    proceso.wait()


def puerto_libre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PUERTO)) != 0


def pedir(ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo else None
    peticion = urllib.request.Request(f"http://127.0.0.1:{PUERTO}{ruta}", data=datos,
                                      headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=5) as r:
        return json.load(r)


def esperar_salud():
    for _ in range(60):
        try:
            return pedir("/salud")
        except OSError:
            time.sleep(0.5)
    return None


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append(ok)
    linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
    print(textwrap.fill(linea, 90, subsequent_indent="      "))
    return ok


def recorrido(resultados):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        clon = Path(tmp) / "proyecto"
        r = subprocess.run(["git", "clone", "--quiet", ".", str(clon)], capture_output=True)
        if r.returncode != 0:
            paso(resultados, "FRIO-1", "clon limpio", False, "git clone fallo")
            return
        archivos = subprocess.run(["git", "ls-files"], cwd=clon, capture_output=True,
                                  text=True, encoding="utf-8").stdout.splitlines()
        paso(resultados, "FRIO-1", "clon limpio", bool(archivos), f"{len(archivos)} archivos llegan desde git")

        texto = (clon / README).read_text(encoding="utf-8")
        entorno = dict(os.environ)
        for nombre in ("PYTHONPATH", "VIRTUAL_ENV", "GEMINI_API_KEY", "GOOGLE_API_KEY",
                       "MODO_MODELO", "PERMITIR_RESPALDO"):
            entorno.pop(nombre, None)
        scripts = clon / "venv" / ("Scripts" if WINDOWS else "bin")
        entorno["PATH"] = f"{scripts}{os.pathsep}{entorno['PATH']}"
        entorno["PYTHONUTF8"] = "1"

        pasos = [ln for ln in lineas_de_codigo(texto, "instalacion", "pip install")
                 if not ln.startswith(("source", ".\\", "git ", "cd "))]
        if not pasos:
            paso(resultados, "FRIO-2", "instalacion", False, "el README no trae comandos de instalacion")
            return
        for orden in pasos:
            codigo, ultima = ejecutar(orden, clon, entorno)
            if codigo != 0:
                paso(resultados, "FRIO-2", "instalacion", False, f"{orden!r} termina con {codigo}: {ultima}")
                return
        paso(resultados, "FRIO-2", "instalacion", True, f"{len(pasos)} comandos del README terminaron bien")

        codigo, ultima = ejecutar("python -m pytest -q", clon, entorno)
        paso(resultados, "FRIO-3", "pruebas", codigo == 0, ultima)

        arranque = lineas_de_codigo(texto, "arrancar", "uvicorn")
        arranque = [ln for ln in arranque if "uvicorn" in ln]
        if not arranque:
            paso(resultados, "FRIO-4", "arranque", False, "el README no dice como arrancar sin Docker")
            return
        if not puerto_libre():
            paso(resultados, "FRIO-4", "arranque", False, f"el puerto {PUERTO} esta ocupado; libéralo")
            return
        orden, entorno_api = separar_variables(arranque[0], entorno)
        servidor = subprocess.Popen(orden if WINDOWS else "exec " + orden, shell=True, cwd=clon,
                                    env=entorno_api, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            salud = esperar_salud()
            paso(resultados, "FRIO-4", "arranque", salud is not None,
                 f"/salud responde {salud}" if salud else "el servicio no respondio en 30 segundos")
            if salud:
                r = pedir("/consultas", {"pregunta": PREGUNTA})
                ok = any(f.startswith("schema.yml") for f in r.get("fuentes", []))
                paso(resultados, "FRIO-5", "consulta", ok, f"fuentes: {r.get('fuentes')}")
        finally:
            detener(servidor)


def main():
    resultados = []
    recorrido(resultados)
    print(f"\n{sum(resultados)} de {len(resultados)} pasos cumplidos")
    return 0 if resultados and all(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
