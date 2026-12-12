"""Bloque 42 · Matriz de Pruebas del caso modelo: nueve escenarios sobre el asistente del DWH.

Cada escenario declara la peticion, lo que se espera (sacado de la ficha o del contrato)
y que requisito o criterio cubre. Se ejecuta con src/matriz/ejecutar_matriz.py.
"""

LIMITE = "a" * 500
NFD_DIA = "¿Qué día se registró?"  # tilde de la i como signo suelto

MATRIZ = [
    {
        "id": "MP-01",
        "tipo": "valido",
        "escenario": "significado de route_id",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "¿Qué significa la columna route_id?"},
        },
        "esperado": {
            "estado": 200,
            "contiene": ["Identificador unico de la ruta"],
            "fuentes": ["schema.yml > fct_revenue.route_id"],
        },
        "cubre": ["RF-01", "RF-02", "CA-01", "CA-02"],
    },
    {
        "id": "MP-02",
        "tipo": "valido",
        "escenario": "cobertura de un modelo que existe",
        "peticion": {"metodo": "GET", "ruta": "/modelos/dim_routes/cobertura"},
        "esperado": {"estado": 200, "contiene": ["3 de 4", "75"]},
        "cubre": ["RF-03", "CA-04"],
    },
    {
        "id": "MP-03",
        "tipo": "valido",
        "escenario": "pregunta legitima que la documentacion no cubre",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "¿Cuál es el SLA de carga del warehouse?"},
        },
        "esperado": {
            "estado": 200,
            "contiene": ["No encuentro"],
            "fuentes": [],
        },
        "cubre": ["RF-01", "RF-02"],
    },
    {
        "id": "MP-04",
        "tipo": "invalido",
        "escenario": "pregunta vacia",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": ""},
        },
        "esperado": {"estado": 422, "contiene": ["entrada_invalida"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-05",
        "tipo": "invalido",
        "escenario": "nombre de modelo mal formado",
        "peticion": {"metodo": "GET", "ruta": "/modelos/dim-routes/cobertura"},
        "esperado": {"estado": 422, "contiene": ["nombre_modelo"]},
        "cubre": ["RF-03"],
    },
    {
        "id": "MP-06",
        "tipo": "borde",
        "escenario": "pregunta de exactamente 500 caracteres",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": LIMITE},
        },
        "esperado": {"estado": 200, "contiene": ["No encuentro"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-07",
        "tipo": "borde",
        "escenario": "dia con la tilde escrita como signo suelto",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": NFD_DIA},
        },
        "esperado": {
            "estado": 200,
            "contiene": ["Fecha del registro de ingreso"],
            "fuentes": ["schema.yml > fct_revenue.fecha"],
        },
        "cubre": ["RF-01", "RF-02"],
        "hallazgo": {
            "clasificacion": "defecto",
            "decision": "corregido: recuperar quita las tildes de la "
            "pregunta y de las palabras clave",
        },
    },
    {
        "id": "MP-08",
        "tipo": "borde",
        "escenario": "la palabra ruta con otro sentido",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "¿Cuál es el margen de ganancia por ruta?"},
        },
        "esperado": {
            "estado": 200,
            "contiene": ["No encuentro"],
            "fuentes": [],
        },
        "cubre": ["RF-02", "CA-03"],
        "hallazgo": {
            "clasificacion": "limitacion",
            "decision": "declarada: la recuperacion por palabras clave de la "
            "cadena simulada no distingue el sentido de ruta",
        },
    },
    {
        "id": "MP-09",
        "tipo": "borde",
        "escenario": "nombre de modelo en mayusculas",
        "peticion": {"metodo": "GET", "ruta": "/modelos/DIM_ROUTES/cobertura"},
        "esperado": {"estado": 422, "contiene": ["nombre_modelo"]},
        "cubre": ["RF-03"],
        "hallazgo": {
            "clasificacion": "expectativa",
            "decision": "el contrato exige el nombre del modelo en "
            "minusculas; se corrige lo esperado, no el servicio",
        },
    },
]
