"""Bloque 41 · Elige qué modelo usar cuando MODO_MODELO=real pero falta la clave o la cuota.

Sin PERMITIR_RESPALDO=1 la falta de clave falla a la vista (503), para no hacer pasar
respuestas simuladas por reales sin que quien despliega lo haya pedido explícitamente.
"""

import config


class ModeloNoDisponible(Exception):
    """No hay un modelo utilizable y el respaldo no está permitido."""


def motivo_real_no_disponible():
    """Por qué no se puede usar el modelo real en este momento, o None si sí se puede."""
    if not config.modelo_configurado():
        return "falta GEMINI_API_KEY"
    return None


def elegir_modelo():
    """"simulado", "real" o "respaldo"; lanza ModeloNoDisponible si no hay ninguno disponible."""
    if config.modo_modelo() == "simulado":
        return "simulado"
    motivo = motivo_real_no_disponible()
    if motivo is None:
        return "real"
    if config.respaldo_permitido():
        return "respaldo"
    raise ModeloNoDisponible(motivo)
