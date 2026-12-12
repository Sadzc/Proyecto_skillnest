"""Bloque 44 · Verifica que el README sea completo y que no mienta (README-1 a README-8).

Uso (desde la raíz del repo, con el venv activo):  python -m src.verificadores.verificar_readme
"""

import re
import subprocess
import sys
import textwrap
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.append(str(RAIZ / "api"))

import buscar_secretos
from src.verificadores.contar_friccion import normal, secciones

README = Path("README.md")
COMPOSE = Path("api/compose.yml")
DOCKERFILE = Path("api/Dockerfile")
SECCIONES = {
    "requisitos": "Requisitos",
    "instalacion": "Instalación",
    "configuracion": "Configuración",
    "arrancar": "Cómo arrancar",
    "comprobar": "Cómo comprobar",
    "pruebas": "Pruebas",
    "decisiones": "Decisiones",
    "limitaciones": "Limitaciones",
    "estructura": "Estructura",
    "problemas": "Problemas frecuentes",
}
MODULOS = {"pytest", "venv", "uvicorn", "pip"}
# Rutas que existen solo en el equipo de quien instala (están en .gitignore).
PERMITIDAS = {".env", "venv", "venv/", "vectorstore/"}
EXTENSIONES = (".py", ".md", ".yml", ".yaml", ".txt", ".png", ".json", ".jsonl", ".ini")
# Nombres que el README cita y que no son archivos del repositorio.
NO_SON_ARCHIVOS = {"schema.yml"}


def cuerpo_de(texto, clave):
    for titulo, cuerpo in secciones(texto).items():
        if clave in titulo:
            return cuerpo
    return ""


def candidatos(texto):
    """Comandos del README: líneas de bloques y código en línea, sin variables antepuestas."""
    comandos = []
    for bloque in re.findall(r"```[^\n]*\n(.*?)```", texto, re.S):
        comandos += [ln.strip() for ln in bloque.splitlines()]
    sin_bloques = re.sub(r"```.*?```", "", texto, flags=re.S)
    comandos += re.findall(r"`([^`\n]+)`", sin_bloques)
    comandos = [re.sub(r"^(?:[A-Z][A-Z0-9_]*=\S+ +)+", "", c) for c in comandos]
    return [c for c in comandos if c and not c.startswith("#")]


def secciones_presentes(texto):
    titulos = list(secciones(texto))
    faltan = [n for c, n in SECCIONES.items() if not any(c in t for t in titulos)]
    if faltan:
        return False, "faltan las secciones: " + ", ".join(faltan)
    return True, f"{len(SECCIONES)} secciones presentes"


def variables(texto):
    ejemplo = Path(".env.example").read_text(encoding="utf-8")
    declaradas = set(re.findall(r"^([A-Z][A-Z0-9_]*)=", ejemplo, re.M))
    leidas = set()
    for ruta in Path("api").glob("*.py"):
        leidas |= set(re.findall(r'environ\.get\("([A-Z0-9_]+)"', ruta.read_text(encoding="utf-8")))
    cuerpo = cuerpo_de(texto, "configuracion")
    lineas = {}
    for n in re.findall(r"`([A-Z][A-Z0-9_]{2,})`", cuerpo):
        lineas.setdefault(n, next(ln for ln in cuerpo.splitlines() if f"`{n}`" in ln))
    problemas = [f"{n} se lee en el codigo y no esta en .env.example" for n in sorted(leidas - declaradas)]
    problemas += [f"{n} no esta documentada en el README" for n in sorted(declaradas - set(lineas))]
    problemas += [f"{n} esta en el README y no existe" for n in sorted(set(lineas) - declaradas)]
    for n, linea in sorted(lineas.items()):
        if not re.search(r"\((secreto|configuracion)\)", normal(linea)):
            problemas.append(f"{n} no dice si es secreto o dato")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(declaradas)} variables, todas documentadas"


def comandos_validos(texto):
    problemas, vistos = [], 0
    for c in candidatos(texto):
        if m := re.match(r"python3? +-m +([\w.]+)", c):
            vistos += 1
            modulo = m.group(1)
            if modulo.startswith(("src.", "api.")):
                if not Path(modulo.replace(".", "/") + ".py").is_file():
                    problemas.append(f"no existe el modulo {modulo}")
            elif modulo not in MODULOS:
                problemas.append(f"modulo desconocido: {c}")
        elif m := re.match(r"python3? +(\S+\.py)", c):
            vistos += 1
            if not Path(m.group(1)).is_file():
                problemas.append(f"no existe {m.group(1)}")
        elif m := re.match(r"(?:cp +(\S+) +\S+$|.*pip install -r +(\S+))", c):
            vistos += 1
            archivo = m.group(1) or m.group(2)
            if not Path(archivo).is_file():
                problemas.append(f"no existe {archivo}")
    if vistos == 0:
        return False, "el README no trae ningun comando que ejecutar"
    if problemas:
        return False, "; ".join(sorted(set(problemas)))
    return True, f"{vistos} comandos apuntan a archivos que existen"


def rutas_validas(texto):
    problemas, vistas = [], set()
    sin_bloques = re.sub(r"```.*?```", "", texto, flags=re.S)
    for c in re.findall(r"`([^`\s]+)`", sin_bloques):
        if c.startswith(("/", "http")) or c in PERMITIDAS | NO_SON_ARCHIVOS:
            continue
        if re.search(r"[{}*<>=]", c):
            continue
        if "/" in c or c.endswith(EXTENSIONES):
            vistas.add(c)
            if not Path(c.rstrip("/")).exists():
                problemas.append(f"no existe {c}")
    if not vistas:
        return False, "el README no cita ningun archivo del proyecto"
    if problemas:
        return False, "; ".join(sorted(set(problemas)))
    return True, f"{len(vistas)} rutas citadas, todas existen"


def puertos(texto):
    reales = set(re.findall(r'"(\d+):\d+"', COMPOSE.read_text(encoding="utf-8")))
    citados = set(re.findall(r"127\.0\.0\.1:(\d+)", texto))
    problemas = [f"el puerto {p} de compose.yml no esta" for p in sorted(reales - citados)]
    problemas += [f"el README usa {p} y compose.yml no" for p in sorted(citados - reales)]
    if problemas:
        return False, "; ".join(problemas)
    return True, "puertos del README: " + ", ".join(sorted(reales))


def sin_secretos(texto):
    hallazgos = []
    for n, linea in enumerate(texto.splitlines(), start=1):
        if buscar_secretos.CLAVE_GOOGLE.search(linea):
            hallazgos.append(f"linea {n}: clave")
        if buscar_secretos.ASIGNACION.search(linea):
            hallazgos.append(f"linea {n}: valor de secreto")
    if hallazgos:
        return False, "; ".join(hallazgos)
    return True, "ninguna clave ni valor de secreto"


def version_de_python(texto):
    imagen = re.search(r"FROM python:(\d+\.\d+)", DOCKERFILE.read_text(encoding="utf-8")).group(1)
    citada = re.findall(r"Python (\d+\.\d+)", texto)
    if imagen not in citada:
        dice = ", ".join(citada) or "ninguna"
        return False, f"la imagen usa {imagen}; el README dice {dice}"
    return True, f"el README y la imagen coinciden: Python {imagen}"


def pruebas_ejecutan(texto):
    if "python -m pytest -q" not in texto:
        return False, "el README no dice como ejecutar las pruebas"
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x"], capture_output=True, text=True)
    ultima = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    if r.returncode != 0:
        return False, f"pytest termina con {r.returncode}: {ultima}"
    return True, "el comando de pruebas del README termina bien"


def main():
    texto = README.read_text(encoding="utf-8")
    comprobaciones = [
        ("README-1", "secciones", secciones_presentes),
        ("README-2", "variables", variables),
        ("README-3", "comandos", comandos_validos),
        ("README-4", "rutas", rutas_validas),
        ("README-5", "puertos", puertos),
        ("README-6", "secretos", sin_secretos),
        ("README-7", "version de Python", version_de_python),
        ("README-8", "pruebas", pruebas_ejecutan),
    ]
    cumplidas = 0
    for id_, nombre, regla in comprobaciones:
        ok, evidencia = regla(texto)
        cumplidas += ok
        linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 90, subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
