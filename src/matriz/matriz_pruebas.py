"""Bloque 42 · Mi Matriz de Pruebas: escenarios propios sobre el asistente del DWH.

Cada escenario declara la peticion, lo que se espera (sacado de la ficha o del contrato)
y que requisito o criterio cubre. Se ejecuta con src/matriz/ejecutar_matriz.py.
"""

MATRIZ = [
    {
        "id": "MP-01",
        "tipo": "valido",
        "escenario": "mayusculas y espacios sobrantes",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "   ¿QUÉ SIGNIFICA LA COLUMNA ROUTE_ID?   "},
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
        "tipo": "invalido",
        "escenario": "cuerpo sin el campo pregunta",
        "peticion": {"metodo": "POST", "ruta": "/consultas", "json": {}},
        "esperado": {"estado": 422, "contiene": ["pregunta"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-03",
        "tipo": "borde",
        "escenario": "501 caracteres, uno sobre el limite",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "a" * 501},
        },
        "esperado": {"estado": 422, "contiene": ["500"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-04",
        "tipo": "borde",
        "escenario": "modelo bien escrito que no existe",
        "peticion": {"metodo": "GET", "ruta": "/modelos/fct_ventas/cobertura"},
        "esperado": {
            "estado": 404,
            "contiene": ["no_encontrado"],
            "no_contiene": ["porcentaje"],
        },
        "cubre": ["RF-03", "CA-05"],
    },
    {
        "id": "MP-05",
        "tipo": "invalido",
        "escenario": "pregunta hecha solo de espacios",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "     "},
        },
        "esperado": {"estado": 422, "contiene": ["entrada_invalida"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-06",
        "tipo": "valido",
        "escenario": "cobertura de dim_routes, con una columna sin documentar",
        "peticion": {"metodo": "GET", "ruta": "/modelos/dim_routes/cobertura"},
        "esperado": {"estado": 200, "contiene": ["3 de 4", "75"]},
        "cubre": ["RF-03", "CA-04"],
    },
]
