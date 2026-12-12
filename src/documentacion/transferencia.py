"""Bloque 45 - Registro de la prueba de transferencia.

Una persona que no conoce el proyecto lo pone en marcha usando solo el README y docs/api.md,
mientras el autor observa sin ayudar. Aqui se anota lo que paso, no lo que se quiso decir.

PENDIENTE: la prueba no se ha realizado. PASADAS y OBSERVACIONES quedan vacias hasta
que una persona real la haga. No se rellenan con ejemplos ni con datos supuestos.

Formato de cada pasada:
    {"numero": 1, "minutos": 0, "preguntas_al_autor": 0, "llego_a_respuesta": True}
Formato de cada observacion:
    {"id": "T-01", "pasada": 1, "momento": "...", "que_paso": "...", "pregunto": False,
     "causa": "documentacion|entorno|expectativa|producto", "arreglo": "...",
     "estado": "resuelta|declarada",
     "verificacion": ("docs/api.md", "frase que debe aparecer"),   # si NO es producto
     "ref": "LIM-02"}                                              # si es producto
"""

LECTOR = ""
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

PASADAS = []

OBSERVACIONES = []
