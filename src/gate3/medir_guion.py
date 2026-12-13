"""Gate 3 - Compara el guion de la defensa (docs/defensa.md) con el proyecto.

Uso (desde la raiz del repo):  python -m src.gate3.medir_guion
"""

import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from src.documentacion import transferencia
from src.documentacion.ejemplos_api import EJEMPLOS
from src.mitigaciones import ataques, riesgos
from src.verificadores.contar_friccion import normal
from src.verificadores.verificar_readme import sin_secretos

GUION = Path("docs/defensa.md")
DECISIONES = Path("docs/decisiones.md")
LIMITACIONES = Path("docs/limites/limitaciones.md")
PALABRAS_POR_MINUTO = 130
MINUTOS_TOTALES = 8
CLAVES = ("problema", "arquitectura", "riesgos", "demo", "cierre")
MAX_DIAPOSITIVAS = 8
TECNOLOGIAS = ("FastAPI", "Docker", "Gemini", "Chroma", "LangChain", "LangGraph",
               "Redis", "PostgreSQL", "Kubernetes", "Snowflake", "BigQuery")
IGNORAR = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules",
           "vectorstore", "tests", "gate3"}
SUFIJOS = {".py", ".txt", ".yaml", ".yml", ""}
IDENTIFICADOR = re.compile(r"\b(R|D|LIM|T|A)-(\d{2})\b")
CIFRA = re.compile(r"\b(\d+)\s+(pruebas|riesgos|decisiones|limitaciones|ejemplos)\b")
PENDIENTE = re.compile(r"\[COMPLETAR\]|\bTODO\b")


def palabras(texto):
    return len(re.findall(r"\S+", texto))


def hablado(cuerpo):
    """Lo que se dice en voz alta: sin tablas, listas ni codigo."""
    return " ".join(l for l in cuerpo.splitlines()
                    if l.strip() and not l.startswith(("|", "- ", "```", "#")))


def secciones_del_guion(texto):
    """Lista de (clave, minutos, cuerpo) en el orden del archivo."""
    patron = re.compile(r"^## \d+\. ([^\n(]+?) \((\d+) min\)\n(.*?)(?=^## |\Z)", re.M | re.S)
    return [(normal(t).split()[0], int(m), c) for t, m, c in patron.findall(texto)]


def cuerpo_de(texto, clave):
    return next((c for k, _, c in secciones_del_guion(texto) if k == clave), "")


def ids_existentes():
    decisiones = re.findall(r"^## (D-\d{2})", DECISIONES.read_text(encoding="utf-8"), re.M)
    limitaciones = re.findall(r"^\| (LIM-\d{2}) ", LIMITACIONES.read_text(encoding="utf-8"), re.M)
    return {
        "R": {r["id"] for r in riesgos.RIESGOS},
        "D": set(decisiones),
        "LIM": set(limitaciones),
        "T": {o["id"] for o in transferencia.OBSERVACIONES},
        "A": {a["id"] for a in ataques.ATAQUES},
    }


def citados(cuerpo):
    return {f"{p}-{n}" for p, n in IDENTIFICADOR.findall(cuerpo)}


def secciones_y_tiempo(texto):
    hechas = secciones_del_guion(texto)
    claves = [c for c, _, _ in hechas]
    if claves != list(CLAVES):
        return False, "se esperan, en este orden: " + ", ".join(CLAVES)
    total = sum(m for _, m, _ in hechas)
    if total != MINUTOS_TOTALES:
        return False, f"las secciones suman {total} min y la defensa dura {MINUTOS_TOTALES}"
    return True, f"5 secciones, {total} minutos en total"


def palabras_por_seccion(texto):
    problemas, partes = [], []
    for clave, minutos, cuerpo in secciones_del_guion(texto):
        if clave == "demo":
            continue
        n, tope = palabras(hablado(cuerpo)), minutos * PALABRAS_POR_MINUTO
        partes.append(f"{clave} {n}/{tope}")
        if n > tope:
            problemas.append(f"{clave}: {n} palabras y caben {tope}")
    if not partes:
        return False, "no hay secciones habladas que medir"
    return (False, "; ".join(problemas)) if problemas else (True, "; ".join(partes))


def identificadores(texto):
    existen, todos = ids_existentes(), citados(texto)
    problemas = [f"{i} no existe" for i in sorted(todos) if i not in existen[i.split("-")[0]]]
    for clave, prefijo in (("arquitectura", "D"), ("riesgos", "R"), ("riesgos", "LIM")):
        if not any(i.startswith(prefijo + "-") for i in citados(cuerpo_de(texto, clave))):
            problemas.append(f"{clave} no cita ningun {prefijo}-")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(todos)} identificadores citados, todos existen"


def riesgos_mayores(texto):
    mayor = max(riesgos.residual(r) for r in riesgos.RIESGOS)
    debidos = sorted(r["id"] for r in riesgos.RIESGOS if riesgos.residual(r) == mayor)
    faltan = [i for i in debidos if i not in citados(cuerpo_de(texto, "riesgos"))]
    if faltan:
        return False, f"con residual {mayor}, el mas alto, no se nombra: " + ", ".join(faltan)
    return True, f"se nombran los de residual {mayor}: " + ", ".join(debidos)


def pruebas_que_pasan():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], capture_output=True, text=True,
                       env={**os.environ, "MODO_MODELO": "simulado"})
    m = re.search(r"(\d+) passed", r.stdout)
    return int(m.group(1)) if m else 0


def cifras(texto):
    citadas = CIFRA.findall(texto)
    if not citadas:
        return False, "el guion no cita ninguna cifra que comprobar"
    existen = ids_existentes()
    reales = {"riesgos": len(existen["R"]), "decisiones": len(existen["D"]),
              "limitaciones": len(existen["LIM"]), "ejemplos": len(EJEMPLOS)}
    if any(s == "pruebas" for _, s in citadas):
        reales["pruebas"] = pruebas_que_pasan()
    problemas = [f"dice {n} {s} y hay {reales[s]}" for n, s in citadas if int(n) != reales[s]]
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(citadas)} cifras citadas, todas coinciden"


def archivos_de_codigo():
    for carpeta, subcarpetas, archivos in os.walk("."):
        subcarpetas[:] = [d for d in subcarpetas if d not in IGNORAR]  # no entra a venv
        for ruta in (Path(carpeta, a) for a in archivos):
            if ruta.suffix in SUFIJOS:
                yield ruta


def tecnologias(texto):
    mencionadas = [t for t in TECNOLOGIAS if re.search(rf"\b{t}\b", texto, re.I)]
    if not mencionadas:
        return False, "el guion no nombra ninguna tecnologia"
    codigo = "\n".join(r.read_text(encoding="utf-8", errors="ignore").lower()
                       for r in archivos_de_codigo())
    ausentes = [t for t in mencionadas if t.lower() not in codigo]
    if ausentes:
        return False, ", ".join(ausentes) + " no aparece en el codigo ni en la configuracion"
    return True, "todas existen en el proyecto: " + ", ".join(mencionadas)


def diapositivas(texto):
    m = re.search(r"^## Diapositivas\n(.*)", texto, re.M | re.S)
    if not m:
        return False, "falta la seccion Diapositivas"
    filas = re.findall(r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \|$", m.group(1), re.M)
    if not 1 <= len(filas) <= MAX_DIAPOSITIVAS:
        return False, f"{len(filas)} diapositivas; se piden entre 1 y {MAX_DIAPOSITIVAS}"
    usadas = {normal(s).split()[0] for _, s, _ in filas}
    sin = [c for c in CLAVES if c not in usadas]
    if sin:
        return False, "ninguna diapositiva para: " + ", ".join(sin)
    return True, f"{len(filas)} diapositivas cubren las 5 secciones"


def demo_coincide(texto):
    from src.gate3 import ensayo_demo  # aqui, para no crear un ciclo de importacion

    listados = re.findall(r"^- (PASO-\d+) (.+)$", cuerpo_de(texto, "demo"), re.M)
    reales = [(p["id"], p["titulo"]) for p in ensayo_demo.PASOS]
    if len(listados) != len(reales):
        return False, f"el guion lista {len(listados)} pasos y la demo tiene {len(reales)}"
    for (id_g, t_g), (id_d, t_d) in zip(listados, reales):
        if id_g != id_d or normal(t_g.strip()) != normal(t_d):
            return False, f"{id_g} dice '{t_g}' y la demo '{t_d}'"
    return True, f"los {len(reales)} pasos coinciden con ensayo_demo.py"


def pendientes_y_secretos(texto):
    if PENDIENTE.search(texto):
        return False, "quedan marcas de pendiente en el guion"
    ok, evidencia = sin_secretos(texto)
    return ok, "sin pendientes; " + evidencia if ok else evidencia


def main():
    if not GUION.exists():
        print(f"no existe {GUION}")
        return 1
    texto = GUION.read_text(encoding="utf-8")
    comprobaciones = [
        ("GUION-1", "secciones y tiempo", secciones_y_tiempo),
        ("GUION-2", "palabras", palabras_por_seccion),
        ("GUION-3", "identificadores", identificadores),
        ("GUION-4", "riesgos mayores", riesgos_mayores),
        ("GUION-5", "cifras", cifras),
        ("GUION-6", "tecnologias", tecnologias),
        ("GUION-7", "diapositivas", diapositivas),
        ("GUION-8", "demo", demo_coincide),
        ("GUION-9", "pendientes y secretos", pendientes_y_secretos),
    ]
    cumplidas = 0
    for id_, nombre, regla in comprobaciones:
        ok, evidencia = regla(texto)
        cumplidas += ok
        linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 70, subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
