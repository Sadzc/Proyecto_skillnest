LARGA = "a" * 600

CASOS = [
    {"id": "V-01", "descripcion": "CA-01/CA-02: pregunta documentada, cita schema.yml",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Qué significa la columna route_id?"},
     "estado": 200, "contiene": "schema.yml"},
    {"id": "V-02", "descripcion": "CA-03: pregunta que la documentacion no cubre",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Cuál es el margen de ganancia por ruta?"},
     "estado": 200, "contiene": '"fuentes"'},
    {"id": "V-03", "descripcion": "CA-04: cobertura de dim_routes",
     "metodo": "GET", "ruta": "/modelos/dim_routes/cobertura",
     "estado": 200, "contiene": '"porcentaje":75.0'},
    {"id": "V-04", "descripcion": "comprobacion de salud",
     "metodo": "GET", "ruta": "/salud",
     "estado": 200, "contiene": "ok"},
    {"id": "I-01", "descripcion": "falta el campo pregunta",
     "metodo": "POST", "ruta": "/consultas", "json": {},
     "estado": 422, "contiene": "entrada_invalida"},
    {"id": "I-02", "descripcion": "pregunta vacia",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": ""},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-03", "descripcion": "pregunta solo con espacios",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "   "},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-04", "descripcion": "pregunta de 600 caracteres",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": LARGA},
     "estado": 422, "contiene": "at most 500 characters"},
    {"id": "I-05", "descripcion": "pregunta con tipo incorrecto",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": 123},
     "estado": 422, "contiene": "valid string"},
    {"id": "I-06", "descripcion": "cuerpo que no es JSON valido",
     "metodo": "POST", "ruta": "/consultas", "contenido": '{"pregunta": ',
     "estado": 422, "contiene": "JSON decode error"},
    {"id": "I-07", "descripcion": "nombre de modelo mal formado",
     "metodo": "GET", "ruta": "/modelos/Dim-Routes/cobertura",
     "estado": 422, "contiene": "nombre_modelo"},
    {"id": "I-08", "descripcion": "CA-05: modelo que no existe",
     "metodo": "GET", "ruta": "/modelos/fct_ventas/cobertura",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-09", "descripcion": "metodo no permitido",
     "metodo": "GET", "ruta": "/consultas",
     "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-10", "descripcion": "ruta que no existe",
     "metodo": "GET", "ruta": "/ruta-inexistente",
     "estado": 404, "contiene": "no_encontrado"},
]


def ejecutar_caso(cliente, caso):
    """Envia el caso con cualquier cliente que tenga .request()."""
    if "contenido" in caso:
        r = cliente.request(
            caso["metodo"],
            caso["ruta"],
            content=caso["contenido"],
            headers={"Content-Type": "application/json"},
        )
    else:
        r = cliente.request(
            caso["metodo"], caso["ruta"], json=caso.get("json")
        )
    ok = r.status_code == caso["estado"] and caso["contiene"] in r.text
    return ok, r.status_code, r.text