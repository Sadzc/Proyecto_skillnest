import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# El flujo RAG vive en src/ (módulos sin paquete): se agrega esa carpeta al path de importación.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from recuperacion import MODELO_LLM
from servicio_rag import CITA_INVALIDA, cargar_indice
from servicio_rag import responder as responder_rag

# Simulación del schema.yml del DWH. Es la misma que usa agente_con_herramientas.py
# (ese módulo no se puede importar aquí porque exige GEMINI_API_KEY al cargarse).
SCHEMA = {
    "fct_revenue": {
        "descripcion": "Tabla de hechos con los ingresos diarios por ruta.",
        "columnas": {
            "route_id": "Identificador único de la ruta.",
            "fecha": "Fecha del registro de ingreso.",
            "ingresos": "Monto total de ingresos del día.",
            "pasajeros": "Cantidad de pasajeros transportados.",
        },
    },
    "dim_routes": {
        "descripcion": "Dimensión con el catálogo de rutas activas.",
        "columnas": {
            "route_id": "Identificador único de la ruta.",
            "origen": "Ciudad de origen de la ruta.",
            "destino": "Ciudad de destino de la ruta.",
            "activa": None,  # columna sin documentar
        },
    },
}

_vectorstore = None
_chat_model = None


def _obtener_recursos():
    """Carga el índice y crea el cliente de Gemini solo en la primera consulta."""
    global _vectorstore, _chat_model
    if _chat_model is None:
        load_dotenv()
        if not os.environ.get("GEMINI_API_KEY"):
            raise RuntimeError('Falta GEMINI_API_KEY. Defínela en tu ".env".')
        from langchain_google_genai import ChatGoogleGenerativeAI

        _vectorstore = cargar_indice()
        _chat_model = ChatGoogleGenerativeAI(model=MODELO_LLM)
    return _vectorstore, _chat_model


def responder(pregunta):
    """Devuelve (texto, fuentes, trace_id). Las fuentes son solo las citas válidas, sin repetir."""
    vectorstore, chat_model = _obtener_recursos()
    resultado = responder_rag(pregunta, vectorstore, chat_model)
    fuentes = []
    for fuente in resultado["fuentes"].values():
        if fuente != CITA_INVALIDA and fuente not in fuentes:
            fuentes.append(fuente)
    return resultado["respuesta"], fuentes, resultado["trace_id"]


def cobertura(nombre_modelo):
    """Cuenta columnas documentadas. Si el modelo no existe, no entrega números (CA-05)."""
    nombre = nombre_modelo.strip().lower()
    datos = SCHEMA.get(nombre)
    if not datos:
        return {
            "modelo": nombre, "encontrado": False,
            "columnas_documentadas": None, "columnas_totales": None, "porcentaje": None,
            "mensaje": f"No se encontró el modelo '{nombre}' en la documentación del data warehouse.",
        }
    total = len(datos["columnas"])
    documentadas = sum(1 for desc in datos["columnas"].values() if desc)
    porcentaje = round(documentadas / total * 100, 1)
    return {
        "modelo": nombre, "encontrado": True,
        "columnas_documentadas": documentadas, "columnas_totales": total, "porcentaje": porcentaje,
        "mensaje": f"{documentadas} de {total} columnas documentadas ({porcentaje:g} %).",
    }