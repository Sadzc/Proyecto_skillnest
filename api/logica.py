import logging
import sys
import time
import uuid
from pathlib import Path

import config
import respaldo

logger = logging.getLogger("api")

RAIZ = Path(__file__).resolve().parent.parent
sys.path.append(str(RAIZ))

from src.rag.recuperacion import MODELO_LLM
from src.indexar_corpus import RUTA_DBT
from src.servicio_rag import CITA_INVALIDA, cargar_indice
from src.servicio_rag import responder as responder_rag
from src.gobernanza import seguridad
from src.observabilidad import registro_consultas
from src.rag.lector_schema import leer_modelos

# Modelos y columnas leídos de la misma carpeta dbt que se indexa.
SCHEMA = leer_modelos(RUTA_DBT)

_vectorstore = None
_chat_model = None


def _obtener_recursos():
    """Carga el índice y crea el cliente de Gemini solo en la primera consulta."""
    global _vectorstore, _chat_model
    if _chat_model is None:
        clave = config.clave_modelo()  # sin clave: ConfiguracionIncompleta (errores.py -> 503)
        from langchain_google_genai import ChatGoogleGenerativeAI

        _vectorstore = cargar_indice()
        _chat_model = ChatGoogleGenerativeAI(model=MODELO_LLM, google_api_key=clave)
    return _vectorstore, _chat_model


def _responder_simulado(pregunta, modelo="simulado"):
    """Bloque 40/41 · Cadena con datos simulados: sin Gemini, sin vectorstore y sin escribir en rag_logs.jsonl.

    "respaldo" marca el trace_id distinto (resp-) para distinguir en los registros cuándo
    se usó porque el modelo real no estaba disponible, en vez de haberse pedido a propósito.
    """
    from src.rag.cadena_simulada import ejecutar

    texto, fuentes = ejecutar(pregunta)
    prefijo = "resp-" if modelo == "respaldo" else "sim-"
    return texto, fuentes, f"{prefijo}{uuid.uuid4().hex[:12]}"


def responder(pregunta):
    """Devuelve (texto, fuentes, trace_id). Las fuentes son solo las citas válidas, sin repetir.

    Bloque 43: registra la longitud de la pregunta y cuántas fuentes tuvo, nunca su texto.
    """
    inicio = time.perf_counter()
    consumo = {}  # etapas, tokens y costo; solo los llena la cadena con Gemini
    modelo = respaldo.elegir_modelo()  # sin modelo disponible: ModeloNoDisponible (errores.py -> 503)
    try:
        if modelo in ("simulado", "respaldo"):
            texto, fuentes, trace_id = _responder_simulado(pregunta, modelo)
            estado = "rechazada" if texto == seguridad.RECHAZO else modelo
        elif regla := seguridad.detectar_inyeccion(pregunta):
            # Modo real: la pregunta no pasa por src/rag/cadena_simulada.py, se filtra aqui antes de gastar cuota.
            logger.warning("pregunta rechazada regla=%s longitud=%d", regla, len(pregunta))
            texto, fuentes, trace_id = seguridad.RECHAZO, [], f"rech-{uuid.uuid4().hex[:12]}"
            estado = "rechazada"
        else:
            vectorstore, chat_model = _obtener_recursos()
            resultado = responder_rag(pregunta, vectorstore, chat_model)
            fuentes = []
            for fuente in resultado["fuentes"].values():
                if fuente != CITA_INVALIDA and fuente not in fuentes:
                    fuentes.append(fuente)
            texto = seguridad.limpiar_salida(resultado["respuesta"])
            trace_id = resultado["trace_id"]
            estado = "ok"
            consumo = {clave: resultado.get(clave) for clave in ("etapas_ms", "tokens", "costo_usd")}
    except Exception:  # la consulta que falla también queda registrada
        registro_consultas.registrar(pregunta, "error", None, registro_consultas.ms_desde(inicio))
        raise
    registro_consultas.registrar(pregunta, estado, trace_id,
                                 registro_consultas.ms_desde(inicio), **consumo)
    logger.info("consulta atendida longitud=%d fuentes=%d", len(pregunta), len(fuentes))
    return texto, fuentes, trace_id


def cobertura(nombre_modelo):
    """Cuenta columnas documentadas. Devuelve None si el modelo no existe (main.py responde 404)."""
    datos = SCHEMA.get(nombre_modelo)
    if datos is None:
        return None
    total = len(datos["columnas"])
    documentadas = sum(1 for desc in datos["columnas"].values() if desc)
    porcentaje = round(documentadas / total * 100, 1) if total else 0.0
    mensaje = f"{documentadas} de {total} columnas documentadas ({porcentaje:g} %)."
    faltan = [c for c, desc in datos["columnas"].items() if not desc]
    if faltan:
        mensaje += f" Sin descripción: {', '.join(faltan)}."
    return {
        "modelo": nombre_modelo,
        "columnas_documentadas": documentadas, "columnas_totales": total, "porcentaje": porcentaje,
        "mensaje": mensaje,
    }