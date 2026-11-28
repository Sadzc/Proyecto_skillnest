"""Verifica el entorno antes de la corrida final (Gate 2; amplía el chequeo del Bloque 4).

Revisa la versión de Python, las librerías del servicio, GEMINI_API_KEY (sin imprimirla) y
que el índice persistido exista y no esté vacío. Termina con código 1 si algo falta.

Uso (desde la raíz, con el venv activo):  python src/verificar_entorno.py
"""

import os
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

PAQUETES = [
    "google-genai",            # Bloque 4
    "langchain-core",          # indexación, recuperación y cadena
    "langchain-chroma",
    "langchain-google-genai",  # embeddings y modelo de Gemini
    "langgraph",               # punto de supervisión humana
    "python-dotenv",           # lectura de .env
    "pytest",                  # tests/test_gate2.py
]
VARIABLES = ["GEMINI_API_KEY"]
INDICE_DIR = Path(__file__).resolve().parent.parent / "vectorstore"  # = PERSIST_DIR de indexar_corpus.py

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

problemas = []
print("Python:", sys.version.split()[0])
if sys.version_info < (3, 10):
    problemas.append("usar Python 3.10 o superior")

for paquete in PAQUETES:
    try:
        print(f"{paquete}: {version(paquete)}")
    except PackageNotFoundError:
        print(f"{paquete}: NO instalado")
        problemas.append(f"instalar {paquete} (pip install -r requirements.txt)")

for nombre in VARIABLES:
    estado = "definida" if os.getenv(nombre) else "FALTA"
    print(f"{nombre}: {estado}")
    if estado == "FALTA":
        problemas.append(f"definir {nombre} en el archivo .env")

if INDICE_DIR.is_dir() and any(INDICE_DIR.iterdir()):
    print(f"índice en {INDICE_DIR.name}/: ok")
else:
    print(f"índice en {INDICE_DIR.name}/: NO existe o está vacío")
    problemas.append("indexar el corpus (python src/indexar_corpus.py)")

print()
if problemas:
    print("Pendiente: " + "; ".join(problemas))
    sys.exit(1)
print("Entorno listo para la corrida final")
