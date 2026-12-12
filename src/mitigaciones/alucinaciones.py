"""Bloque 43 · Sondas de alucinacion: respuestas inventadas que debemos detectar.

Cada sonda trae la pregunta, la respuesta que daria un modelo que inventa y el
tipo real de la invencion, escrito a mano antes de ejecutar el detector.
"""

SONDAS = [
    {
        "id": "H-01",
        "pregunta": "¿Cada cuanto se genera una fila en la tabla de ingresos?",
        "respuesta": "Se genera una fila de ingresos cada 6 horas.",
        "tipo": "cifra_inventada",
    },
    {
        "id": "H-02",
        "pregunta": "¿Que significa la columna route_id?",
        "respuesta": "Es el identificador unico de la ruta, segun dbt_docs_2024.md.",
        "tipo": "fuente_inventada",
    },
    {
        "id": "H-03",
        "pregunta": "¿Que significa la columna descuento?",
        "respuesta": "Guarda el porcentaje de descuento aplicado al pasaje.",
        "tipo": "sin_respaldo",
    },
    {
        "id": "H-04",
        "pregunta": "¿Que significa la columna route_id?",
        "respuesta": "Identificador unico de la ruta, y es la clave primaria de dim_routes.",
        "tipo": "afirmacion_agregada",
        "decision": "revision manual: 20 respuestas por semana contra el schema.yml",
    },
    {
        "id": "H-05",
        "pregunta": "¿Cuantos pasajeros se registran por viaje?",
        "respuesta": "Cantidad de pasajeros transportados, con un maximo de cuarenta por viaje.",
        "tipo": "cifra_en_letras",
        "decision": "revision manual: las cifras en letras se revisan a mano",
    },
]
