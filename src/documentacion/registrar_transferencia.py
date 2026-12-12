"""Bloque 45 - Escribe docs/pruebas/prueba_transferencia.md desde transferencia.py.

Uso (desde la raiz del repo):
    python -m src.documentacion.registrar_transferencia             # resumen
    python -m src.documentacion.registrar_transferencia --escribir  # escribe el registro
"""

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

from src.documentacion import transferencia as t

REGISTRO = Path("docs/pruebas/prueba_transferencia.md")
PENDIENTE = "pendiente: ninguna persona ha hecho la prueba todavia"


def huella():
    datos = {"lector": t.LECTOR, "pasadas": t.PASADAS, "observaciones": t.OBSERVACIONES}
    texto = json.dumps(datos, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def cumple(pasada):
    return (pasada["llego_a_respuesta"]
            and pasada["minutos"] <= t.META["minutos"]
            and pasada["preguntas_al_autor"] <= t.META["preguntas"])


def resumen():
    if not t.PASADAS:
        return [PENDIENTE]
    lineas = [f"pasada {p['numero']}: {p['minutos']} min, {p['preguntas_al_autor']} preguntas, "
              f"{'cumple la meta' if cumple(p) else 'no cumple'}" for p in t.PASADAS]
    resueltas = sum(o["estado"] == "resuelta" for o in t.OBSERVACIONES)
    lineas.append(f"{len(t.OBSERVACIONES)} observaciones: {resueltas} resueltas, "
                  f"{len(t.OBSERVACIONES) - resueltas} declaradas")
    return lineas


def escribir_registro():
    lineas = [
        "# Prueba de transferencia", "",
        f"Fecha: {date.today().isoformat()}", "",
        f"Lector: {t.LECTOR or 'sin asignar'}", "",
        f"Meta: llegar a la primera respuesta en {t.META['minutos']} minutos o menos "
        "y sin preguntas al autor.", "",
        f"Huella del registro: {huella()}", "",
    ]
    if not t.PASADAS:
        lineas += [f"Estado: **{PENDIENTE}**.", ""]
    else:
        lineas += ["## Pasadas", "",
                   "| Pasada | Minutos | Preguntas al autor | Resultado |", "|---|---|---|---|"]
        lineas += [f"| {p['numero']} | {p['minutos']} | {p['preguntas_al_autor']} | "
                   f"{'cumple' if cumple(p) else 'no cumple'} |" for p in t.PASADAS]
        lineas += ["", "## Observaciones", "",
                   "| ID | Pasada | Momento | Que paso | Causa | Arreglo | Estado |",
                   "|---|---|---|---|---|---|---|"]
        lineas += [f"| {o['id']} | {o['pasada']} | {o['momento']} | {o['que_paso']} | "
                   f"{o['causa']} | {o['arreglo']} | {o['estado']} |" for o in t.OBSERVACIONES]
        lineas.append("")
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas), encoding="utf-8")


def main(argumentos):
    for linea in resumen():
        print(linea)
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"registro escrito en {REGISTRO.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
