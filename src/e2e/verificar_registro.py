"""Bloque 41 · Verifica el registro de ejecución (docs/registros/registro_ejecucion.md) con 6 comprobaciones.
Termina con código 0 solo si se cumplen las seis comprobaciones (REG-1 a REG-6).
"""

import re
import subprocess
import sys
from pathlib import Path

from api.buscar_secretos import ASIGNACION, CLAVE_GOOGLE
from src.e2e.escenarios import ESCENARIOS

REGISTRO = Path("docs/registros/registro_ejecucion.md")
MARCA_INICIO = "<!-- AUTO:INICIO -->"
MARCA_FIN = "<!-- AUTO:FIN -->"
SECCIONES = ("Qué se observó", "Qué no se probó", "Siguiente paso")
MINIMO_CARACTERES = 40


def comando(*args):
    """Corre un comando y devuelve (returncode, stdout+stderr)."""
    r = subprocess.run(args, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def _texto():
    if not REGISTRO.exists():
        raise FileNotFoundError(f"no existe {REGISTRO}")
    return REGISTRO.read_text(encoding="utf-8")


def _secciones_manuales(texto):
    """{titulo: cuerpo} de cada sección "## ..." que aparece después de AUTO:FIN."""
    _, _, manual = texto.partition(MARCA_FIN)
    partes = re.split(r"^##\s+(.+)$", manual, flags=re.MULTILINE)
    cuerpos = {}
    for i in range(1, len(partes), 2):
        cuerpos[partes[i].strip()] = partes[i + 1]
    return cuerpos


# REG-1 ------------------------------------------------------------------------
def estructura():
    texto = _texto()
    if MARCA_INICIO not in texto or MARCA_FIN not in texto:
        return False, "faltan las marcas AUTO:INICIO/AUTO:FIN"
    cuerpos = _secciones_manuales(texto)
    faltan = [s for s in SECCIONES if s not in cuerpos]
    if faltan:
        return False, f"faltan las secciones {faltan}"
    return True, "marcas AUTO:INICIO/AUTO:FIN y las tres secciones presentes"


# REG-2 ------------------------------------------------------------------------
def secciones_completas():
    texto = _texto()
    cuerpos = _secciones_manuales(texto)
    problemas = []
    for titulo in SECCIONES:
        cuerpo = cuerpos.get(titulo, "")
        if "[COMPLETAR]" in cuerpo:
            problemas.append(f"{titulo!r} sigue con [COMPLETAR]")
        elif len(cuerpo.strip()) < MINIMO_CARACTERES:
            problemas.append(f"{titulo!r} tiene menos de {MINIMO_CARACTERES} caracteres")
    if problemas:
        return False, "; ".join(problemas)
    return True, "las tres secciones manuales estan completas"


# REG-3 ------------------------------------------------------------------------
COMMIT = re.compile(r"\|\s*([0-9a-f]{4,40})\s*\((sin cambios|con cambios sin confirmar)\)\s*\|")


def commit_vigente():
    texto = _texto()
    m = COMMIT.search(texto)
    if not m:
        return False, "no se encontro el commit del codigo en la tabla de ejecucion"
    hash_, estado = m.groups()
    if estado != "sin cambios":
        return False, f"el registro dice '({estado})': hay cambios sin confirmar"
    codigo, _ = comando("git", "cat-file", "-e", hash_)
    if codigo != 0:
        return False, f"el hash {hash_} no existe en el repositorio"
    codigo, salida = comando("git", "diff", "--name-only", hash_, "HEAD")
    if codigo != 0:
        return False, f"git diff fallo: {salida}"
    fuera = [
        linea for linea in salida.splitlines()
        if linea and not linea.startswith("docs/")
        and linea not in ("logs/rag_logs.jsonl", "logs/consultas.jsonl")
    ]
    if fuera:
        return False, f"hay cambios desde {hash_} fuera de docs/ y logs/rag_logs.jsonl: {fuera}"
    return True, f"{hash_} sin cambios y sin diferencias fuera de docs/ y logs/rag_logs.jsonl desde entonces"


# REG-4 ------------------------------------------------------------------------
ESCENARIOS_BULLET = re.compile(r"Escenarios:\s*(\d+)\s*de\s*(\d+)\s*cumplidos")
PRUEBAS_BULLET = re.compile(r"Pruebas automáticas:\s*(\d+)\s*pasan,\s*(\d+)\s*fallan")
FILA_ESCENARIO = re.compile(r"^\|\s*(E-\d+)\s*\|[^|]*\|\s*([^|]+?)\s*\|\s*$", re.MULTILINE)


def cifras_coherentes():
    texto = _texto()
    m = ESCENARIOS_BULLET.search(texto)
    if not m:
        return False, "no se encontro la linea de Escenarios"
    cumplidos, total = int(m.group(1)), int(m.group(2))
    esperado = len(ESCENARIOS)
    if total != esperado:
        return False, f"la linea dice {total} escenarios y src/e2e/escenarios.py tiene {esperado}"

    filas = FILA_ESCENARIO.findall(texto)
    if len(filas) != total:
        return False, f"la tabla de escenarios tiene {len(filas)} filas y la linea dice {total}"
    pasa = sum(1 for _, resultado in filas if resultado == "pasa")
    if pasa != cumplidos:
        return False, f"la tabla tiene {pasa} filas 'pasa' y la linea dice {cumplidos} cumplidos"

    m = PRUEBAS_BULLET.search(texto)
    if not m:
        return False, "no se encontro la linea de Pruebas automaticas"
    fallan = int(m.group(2))
    if fallan != 0:
        return False, f"hay {fallan} pruebas automaticas que fallan"
    return True, f"{cumplidos} de {total} escenarios, filas coherentes, 0 pruebas fallan"


# REG-5 ------------------------------------------------------------------------
FILA_COMPONENTE = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*[^|]*\|\s*$", re.MULTILINE)


def respaldos_declarados():
    texto = _texto()
    inicio = texto.find("| Componente | Tipo | Fuente |")
    if inicio == -1:
        return False, "no se encontro la tabla de componentes"
    fin = texto.find("\n\n", inicio)
    tabla = texto[inicio: fin if fin != -1 else len(texto)]
    en_respaldo = [
        nombre.strip() for nombre, tipo in FILA_COMPONENTE.findall(tabla)
        if tipo.strip() == "respaldo"
    ]
    if not en_respaldo:
        return True, "ningun componente esta en modo respaldo"
    observado = _secciones_manuales(texto).get("Qué no se probó", "")
    faltan = [
        nombre for nombre in en_respaldo
        if nombre not in observado or "respaldo" not in observado.lower()
    ]
    if faltan:
        return False, f"'Qué no se probó' no nombra el respaldo de {faltan}"
    return True, f"respaldo declarado en 'Qué no se probó' para {en_respaldo}"


# REG-6 ------------------------------------------------------------------------
def sin_secretos():
    texto = _texto()
    hallazgos = [m.group() for m in CLAVE_GOOGLE.finditer(texto)]
    hallazgos += [m.group(1) for m in ASIGNACION.finditer(texto)]
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos con forma de secreto en el registro"
    _, listado = comando("git", "ls-files", ".env")
    if listado.strip():
        return False, "git sigue el archivo .env"
    return True, "ningun valor con forma de secreto en el registro; .env no versionado"


COMPROBACIONES = [
    ("REG-1", "estructura del registro", estructura),
    ("REG-2", "secciones manuales completas", secciones_completas),
    ("REG-3", "commit vigente", commit_vigente),
    ("REG-4", "cifras coherentes", cifras_coherentes),
    ("REG-5", "respaldos declarados", respaldos_declarados),
    ("REG-6", "sin secretos", sin_secretos),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
