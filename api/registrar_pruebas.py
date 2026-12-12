"""Bloque 36 · Comprueba la cobertura de la tabla de casos, la ejecuta contra el servicio EN MARCHA
(Gemini real) y escribe docs/registros/registro_pruebas.md.

Desde la raíz del repo, con el servidor corriendo:  python api/registrar_pruebas.py [base_url]
Gasta 2 consultas a Gemini (V-01 y V-02).
"""

import json
import sys
from datetime import date
from pathlib import Path

import httpx2

from casos import CASOS, ejecutar_caso

RUTA = Path(__file__).resolve().parent.parent / "docs" / "registros" / "registro_pruebas.md"
ESTADOS_OBLIGATORIOS = (404, 405, 422)
TIMEOUT = 90  # RNF-01: una consulta de más de 90 s cuenta como fallida
COLUMNAS = (
    "Caso", "Descripción", "Petición",
    "Esperado", "Obtenido", "Resultado",
)


def verificar_cobertura(casos):
    errores = []
    validos = [c for c in casos if c["id"].startswith("V-")]
    invalidos = [c for c in casos if c["id"].startswith("I-")]
    if len(validos) < 3:
        errores.append(f"hay {len(validos)} casos validos y se piden 3")
    if len(invalidos) < 5:
        errores.append(f"hay {len(invalidos)} casos invalidos y se piden 5")
    esperados = {c["estado"] for c in invalidos}
    for estado in ESTADOS_OBLIGATORIOS:
        if estado not in esperados:
            errores.append(f"ningun caso invalido espera el estado {estado}")
    return errores


def describir(caso):
    cuerpo = caso.get("contenido")
    if cuerpo is None and "json" in caso:
        cuerpo = json.dumps(caso["json"], ensure_ascii=False)
    texto = f"{caso['metodo']} {caso['ruta']}"
    if cuerpo:
        corto = cuerpo if len(cuerpo) <= 40 else cuerpo[:40] + "..."
        texto += f" {corto}"
    return texto.replace("|", "/")


def registrar(base_url):
    filas = []
    with httpx2.Client(base_url=base_url, timeout=TIMEOUT) as cliente:
        for caso in CASOS:
            try:
                ok, estado, _ = ejecutar_caso(cliente, caso)
            except httpx2.TimeoutException:
                ok, estado = False, f"sin respuesta en {TIMEOUT} s"
            filas.append((caso, ok, estado))
    cumplidos = sum(1 for _, ok, _ in filas if ok)
    lineas = [
        "# Registro de pruebas de la API",
        f"Fecha: {date.today()}",
        f"Servicio probado: {base_url} (cliente: httpx2)",
        f"Resultado: {cumplidos} de {len(filas)} casos cumplidos",
        "",
        "| " + " | ".join(COLUMNAS) + " |",
        "|" + "---|" * len(COLUMNAS),
    ]
    for caso, ok, estado in filas:
        veredicto = "PASA" if ok else "FALLA"
        lineas.append(
            f"| {caso['id']} | {caso['descripcion']} "
            f"| {describir(caso)} | {caso['estado']} "
            f"| {estado} | {veredicto} |"
        )
    RUTA.parent.mkdir(exist_ok=True)
    RUTA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return cumplidos, len(filas)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    errores = verificar_cobertura(CASOS)
    for error in errores:
        print("ERROR:", error)
    if errores:
        sys.exit(1)
    try:
        cumplidos, total = registrar(base)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    print(f"Registro escrito en docs/registros/registro_pruebas.md: {cumplidos} de {total} casos")
    sys.exit(0 if cumplidos == total else 1)