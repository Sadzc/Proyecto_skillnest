"""R12 · Una línea por consulta en logs/consultas.jsonl.

Cada línea trae fecha, pregunta, latencia por etapa, tokens y costo estimado.
La pregunta se guarda sin las claves que pudiera traer. RUTA_CONSULTAS cambia el archivo.
"""

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

from src.gobernanza.seguridad import limpiar_salida

RUTA = Path(__file__).resolve().parents[2] / "logs" / "consultas.jsonl"


def ms_desde(inicio):
    return round((time.perf_counter() - inicio) * 1000, 2)


class CronometroPorEtapa(BaseCallbackHandler):
    """Mide la recuperación (embedding y búsqueda) y la generación dentro de la cadena."""

    def __init__(self):
        self.etapas_ms = {}
        self._inicios = {}

    def on_retriever_start(self, serialized, query, **kwargs):
        self._inicios["recuperacion"] = time.perf_counter()

    def on_retriever_end(self, documents, **kwargs):
        self.etapas_ms["recuperacion"] = ms_desde(self._inicios["recuperacion"])

    def on_chat_model_start(self, serialized, messages, **kwargs):
        self._inicios["generacion"] = time.perf_counter()

    def on_llm_end(self, response, **kwargs):
        self.etapas_ms["generacion"] = ms_desde(self._inicios["generacion"])


def registrar(pregunta, estado, trace_id, total_ms, etapas_ms=None, tokens=None, costo_usd=0.0):
    """Agrega la línea y la devuelve. Si el archivo no se puede escribir, la consulta sigue."""
    tokens = tokens or {}
    entrada = tokens.get("input_tokens") or 0
    total = tokens.get("total_tokens") or 0
    linea = {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "trace_id": trace_id,
        "estado": estado,
        "pregunta": limpiar_salida(pregunta),
        "latencia_ms": {**(etapas_ms or {}), "total": total_ms},
        "tokens_entrada": entrada,
        "tokens_salida": max(total - entrada, 0),
        "costo_usd": costo_usd,
    }
    ruta = Path(os.environ.get("RUTA_CONSULTAS") or RUTA)
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(linea, ensure_ascii=False) + "\n")
    except OSError as error:
        logging.getLogger("api").warning("no se pudo registrar la consulta: %s", type(error).__name__)
    return linea
