import logging
import re

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from langchain_core.exceptions import (
    ModelAPIError,
    ModelAuthenticationError,
    ModelConnectionError,
    ModelPermissionDeniedError,
    ModelRateLimitError,
    ModelTimeoutError,
)
from starlette.exceptions import HTTPException as StarletteHTTPException

from config import ConfiguracionIncompleta
from respaldo import ModeloNoDisponible

logger = logging.getLogger("api")
CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}


def error(estado, codigo, mensaje, **extra):
    contenido = {"codigo": codigo, "mensaje": mensaje, **extra}
    return JSONResponse(status_code=estado, content=contenido)


async def entrada_invalida(request, exc):
    campos = []
    for e in exc.errors():
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": e["msg"]})
    return error(422, "entrada_invalida", "La peticion no cumple el formato esperado.", campos=campos)


async def error_http(request, exc):
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    return error(exc.status_code, codigo, str(exc.detail))


async def error_interno(request, exc):
    # Bloque 39/40: ContratoIncumplido es seguro de registrar entero (nombra componente y campos, nunca valores).
    detalle = str(exc) if type(exc).__name__ == "ContratoIncumplido" else type(exc).__name__
    logger.error("error interno en %s %s: %s", request.method, request.url.path, detalle)
    return error(500, "error_interno", "Ocurrio un error inesperado.")


# Excepción del modelo -> (estado HTTP, codigo, mensaje). Ninguno repite el texto original del error.
ERRORES_MODELO = {
    ModelRateLimitError: (503, "modelo_sin_cuota",
                          "Se agoto la cuota del modelo de IA. Intenta mas tarde."),
    ModelAPIError: (503, "modelo_no_disponible",
                    "El modelo de IA no esta disponible en este momento. Intenta mas tarde."),
    ModelTimeoutError: (504, "modelo_sin_respuesta",
                        "El modelo de IA no respondio a tiempo."),
    ModelConnectionError: (502, "modelo_sin_conexion",
                           "No se pudo conectar con el modelo de IA."),
    ModelAuthenticationError: (500, "modelo_mal_configurado",
                               "El servicio no tiene una credencial valida para el modelo de IA."),
    ModelPermissionDeniedError: (500, "modelo_mal_configurado",
                                 "El servicio no tiene una credencial valida para el modelo de IA."),
}


async def error_modelo(request, exc):
    for tipo, (estado, codigo, mensaje) in ERRORES_MODELO.items():
        if isinstance(exc, tipo):
            break
    logger.error("falla del modelo en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    respuesta = error(estado, codigo, mensaje)
    espera = re.search(r"retryDelay'?:\s*'(\d+)s", str(exc))  # Google indica cuanto esperar
    if estado == 503 and espera:
        respuesta.headers["Retry-After"] = espera.group(1)
    return respuesta


async def sin_configuracion(request, exc):
    logger.error("falta configuracion en %s %s: %s", request.method, request.url.path, exc)
    return error(503, "modelo_sin_configurar",
                 "El servicio no tiene configurada la clave del modelo de IA.")


async def modelo_no_disponible(request, exc):
    # Nunca repite el valor de una clave: solo el motivo fijo de respaldo.motivo_real_no_disponible().
    logger.error("sin modelo disponible en %s %s: %s", request.method, request.url.path, exc)
    return error(503, "modelo_no_disponible", f"El modelo no esta disponible: {exc}.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    for tipo in ERRORES_MODELO:
        app.add_exception_handler(tipo, error_modelo)
    app.add_exception_handler(ConfiguracionIncompleta, sin_configuracion)
    app.add_exception_handler(ModeloNoDisponible, modelo_no_disponible)
    app.add_exception_handler(Exception, error_interno)