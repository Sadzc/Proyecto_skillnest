"""Bloque 35 · Capa HTTP del asistente del DWH. Sin lógica de negocio: valida, llama a logica.py
y devuelve el modelo de respuesta.

Arranque (desde la raíz del repo):  uvicorn main:app --app-dir api --reload
"""

from fastapi import FastAPI

import logica
from esquemas import Cobertura, Consulta, Respuesta

app = FastAPI(
    title="Asistente de documentación del data warehouse",
    version="0.1.0",
    description="Responde preguntas sobre los modelos dbt citando su fuente, "
                "y mide la cobertura de documentación de cada modelo.",
)


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return {"estado": "ok"}


@app.post(
    "/consultas",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Consultar la documentación del DWH",
)
def consultar(consulta: Consulta):
    """Devuelve la respuesta del asistente y los documentos que cita.

    Si la documentación no cubre la pregunta, la respuesta lo dice en vez de inventar.
    """
    texto, fuentes, trace_id = logica.responder(consulta.pregunta)
    return Respuesta(respuesta=texto, fuentes=fuentes, trace_id=trace_id)


@app.get(
    "/modelos/{nombre_modelo}/cobertura",
    response_model=Cobertura,
    tags=["modelos"],
    summary="Cobertura de documentación de un modelo dbt",
)
def consultar_cobertura(nombre_modelo: str):
    """Cuántas columnas del modelo tienen descripción y qué porcentaje representan."""
    return Cobertura(**logica.cobertura(nombre_modelo))