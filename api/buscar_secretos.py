"""Bloque 38 · Verifica que no quedó ningún secreto en el repositorio ni en la imagen (SEC-1 a SEC-5).

Se ejecuta desde la raíz del repositorio. El nombre de la imagen es opcional:
    python api/buscar_secretos.py api-clase:0.3
Los hallazgos se imprimen con el valor parcialmente oculto, para no escribir la clave en la terminal.
"""

import re
import subprocess
import sys
from pathlib import Path

CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
# Nombre de variable secreta: en mayúsculas y con KEY, TOKEN, SECRET o PASSWORD.
NOMBRE = r"(?<![A-Za-z0-9_])[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*"
NOMBRE_SECRETO = re.compile(NOMBRE)
# Un valor, no una referencia: no empieza con $ { < ni está vacío, y tiene al menos 6 caracteres.
VALOR = r"""([^\s"'$\{<][^\s"']{5,})"""
ASIGNACION = re.compile(NOMBRE + r"""\s*[=:]\s*["']?""" + VALOR)
# En Python se exige el valor entre comillas, para no confundir una variable del programa con un valor.
ASIGNACION_PY = re.compile(NOMBRE + r"""\s*=\s*["']""" + VALOR + r"""["']""")
# Variables públicas que algunas imágenes base declaran con KEY en el nombre (no son secretos).
PUBLICAS = ("GPG_KEY",)

CARPETAS_IGNORADAS = {
    ".git", "venv", ".venv", "env", "__pycache__", ".pytest_cache",
    "vectorstore", "chroma_db", "vectorstore_ejemplo",
}
EXTENSIONES_BINARIAS = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".sqlite3", ".bin", ".pyc"}


def ocultar(valor):
    return valor[:3] + "***"


def archivos():
    """Archivos de texto del repositorio, sin las carpetas que no importan ni el propio .env."""
    for ruta in sorted(Path(".").rglob("*")):
        if not ruta.is_file() or ruta.name == ".env":
            continue
        if CARPETAS_IGNORADAS & set(ruta.parts):
            continue
        if ruta.suffix.lower() in EXTENSIONES_BINARIAS:
            continue
        yield ruta


def buscar_en_archivos():
    hallazgos = []
    for ruta in archivos():
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for n, linea in enumerate(texto.splitlines(), start=1):
            for m in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(f"{ruta}:{n} {ocultar(m.group())}")
            regla = ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
            for m in regla.finditer(linea):
                if m.group().split("=")[0].split(":")[0].strip() in PUBLICAS:
                    continue
                hallazgos.append(f"{ruta}:{n} valor {ocultar(m.group(1))}")
    return hallazgos


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def docker_salida(*args):
    r = subprocess.run(["docker", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def archivos_limpios():
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore"


def env_no_versionado():
    _, listado = git("ls-files", ".env")
    return listado == "", "git no sigue el archivo .env"


def ejemplo_sin_valores():
    ruta = Path(".env.example")
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        nombre, _, valor = linea.partition("=")
        if NOMBRE_SECRETO.search(nombre) and valor.strip():
            con_valor.append(nombre)
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def imagen_limpia():
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"
    imagen = sys.argv[1]
    codigo, entorno = docker_salida(
        "image", "inspect", "-f", "{{range .Config.Env}}{{println .}}{{end}}", imagen
    )
    if codigo != 0:
        return False, f"no existe la imagen {imagen}"
    _, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    sospechosos = []
    for linea in (entorno + "\n" + historial).splitlines():
        for m in ASIGNACION.finditer(linea):
            if m.group().split("=")[0].strip() not in PUBLICAS:
                sospechosos.append(ocultar(m.group(1)))
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores"
    return True, f"{imagen} no guarda valores de secretos"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
