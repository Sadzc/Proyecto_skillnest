"""Bloques 35-36 · Capa HTTP del asistente del DWH. Sin lógica de negocio: valida, llama a logica.py
y devuelve el modelo de respuesta (o el error con formato común de errores.py).

"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Path
from fastapi.responses import JSONResponse

import config
import logica
import respaldo
from errores import registrar
from esquemas import Cobertura, Consulta, ErrorRespuesta, Respuesta

app = FastAPI(
    title="Asistente de documentación del data warehouse",
    version="0.2.0",
    description="Responde preguntas sobre los modelos dbt citando su fuente, "
                "y mide la cobertura de documentación de cada modelo.",
)
registrar(app)

ERROR_404 = {404: {"model": ErrorRespuesta, "description": "El modelo no existe."}}
ERROR_422 = {422: {"model": ErrorRespuesta, "description": "Entrada invalida."}}
# Bloque 45 - Fallas del modelo que errores.py ya devuelve y el contrato no declaraba.
ERRORES_MODELO = {
    500: {"model": ErrorRespuesta, "description": "Error interno o credencial del modelo no valida."},
    502: {"model": ErrorRespuesta, "description": "No se pudo conectar con el modelo."},
    503: {"model": ErrorRespuesta, "description": "Modelo no disponible o sin cuota."},
    504: {"model": ErrorRespuesta, "description": "El modelo no respondio a tiempo."},
}
SIN_MODELO = {503: {"description": "No hay un modelo disponible."}}


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio", responses=SIN_MODELO)
def salud():
    """Dice si el servicio tiene clave del modelo (nunca cuál es) o si usa el modelo simulado,
    y qué modelo responderá en realidad ("modelo_activo": simulado, real, respaldo o ninguno)."""
    if config.modo_modelo() == "simulado":
        modelo = "simulado"
    else:
        modelo = "configurado" if config.modelo_configurado() else "sin clave"
    try:
        modelo_activo = respaldo.elegir_modelo()
    except respaldo.ModeloNoDisponible as exc:
        return JSONResponse(status_code=503, content={
            "estado": "error", "entorno": config.entorno(), "modelo": modelo,
            "modelo_activo": "ninguno", "motivo": str(exc),
        })
    return {
        "estado": "ok", "entorno": config.entorno(), "modelo": modelo,
        "modelo_activo": modelo_activo,
    }


@app.post(
    "/consultas",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Consultar la documentación del DWH",
    responses={**ERROR_422, **ERRORES_MODELO},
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
    responses={**ERROR_404, **ERROR_422},
)
def consultar_cobertura(
    nombre_modelo: Annotated[
        str,
        Path(
            pattern=r"^[a-z][a-z0-9_]*$",
            max_length=100,
            description="Nombre del modelo dbt: minúsculas, dígitos y guion bajo.",
            examples=["dim_routes"],
        ),
    ],
):
    """Cuántas columnas del modelo tienen descripción y qué porcentaje representan."""
    resultado = logica.cobertura(nombre_modelo)
    if resultado is None:
        raise HTTPException(404, f"No existe el modelo {nombre_modelo}.")
    return Cobertura(**resultado)