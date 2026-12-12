"""Bloque 38 · Configuración del servicio leída desde variables de entorno.

Nada se lee al importar: la clave se pide solo cuando se necesita, así el servicio arranca
sin ella (/docs y /salud funcionan) y solo falla la consulta que llama a Gemini.
"""

import os

from dotenv import load_dotenv

# Solo para ejecutar sin Docker (uvicorn local): copia las variables de un .env a os.environ
# si el archivo existe. No guarda la clave en ninguna variable de este módulo. Dentro del
# contenedor no hay .env (lo excluye el .dockerignore) y esta línea no hace nada.
load_dotenv()


class ConfiguracionIncompleta(Exception):
    """Falta una variable de entorno obligatoria."""


def entorno():
    """Dato de configuración: no es secreto, tiene valor por omisión."""
    return os.environ.get("ENTORNO", "desarrollo")


def modelo_configurado():
    """Dice si hay clave, nunca cuál es."""
    return bool(os.environ.get("GEMINI_API_KEY"))


def clave_modelo():
    """Devuelve la clave solo cuando se necesita, nunca al importar."""
    clave = os.environ.get("GEMINI_API_KEY")
    if not clave:
        raise ConfiguracionIncompleta("Falta la variable de entorno GEMINI_API_KEY.")
    return clave


def respaldo_permitido():
    """Bloque 41 · Si está en "1", MODO_MODELO=real sin clave usa la cadena simulada en vez de fallar."""
    return os.environ.get("PERMITIR_RESPALDO", "0") == "1"


MODOS_MODELO = ("real", "simulado")


def modo_modelo():
    """Bloque 40 · "simulado" usa la cadena de src/rag/cadena_simulada.py (sin red ni clave); por omisión "real".

    Un valor desconocido falla en vez de caer en silencio a un modo: así un error de tipeo
    (por ejemplo "simulada") no gasta cuota de Gemini ni hace pasar datos simulados por reales.
    """
    modo = os.environ.get("MODO_MODELO", "real").strip().lower()
    if modo not in MODOS_MODELO:
        raise ConfiguracionIncompleta("MODO_MODELO debe ser 'real' o 'simulado'.")
    return modo
