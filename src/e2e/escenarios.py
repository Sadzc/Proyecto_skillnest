"""Bloque 40 · Escenarios de extremo a extremo del asistente de documentación del DWH.

Cada escenario es una pregunta y lo que se espera de la respuesta, escrito ANTES de ejecutar.
Los textos esperados van sin tildes, igual que los datos simulados de src/rag/cadena_simulada.py.

Claves: id, categoria, descripcion, pregunta, estado (HTTP esperado), contiene (fragmentos
obligatorios), no_contiene (opcional) y fuentes (lista exacta; no va en los errores esperados).
"""

LARGA = "a" * 600

ESCENARIOS = [
    {
        "id": "E-01",
        "categoria": "frecuente",
        "descripcion": "significado de route_id",
        "pregunta": "¿Qué significa la columna route_id?",
        "estado": 200,
        "contiene": ["Identificador unico de la ruta"],
        "fuentes": ["schema.yml > fct_revenue.route_id"],
    },
    {
        "id": "E-02",
        "categoria": "frecuente",
        "descripcion": "que guarda pasajeros",
        "pregunta": "¿Qué guarda la columna pasajeros?",
        "estado": 200,
        "contiene": ["Cantidad de pasajeros transportados"],
        "fuentes": ["schema.yml > fct_revenue.pasajeros"],
    },
    {
        "id": "E-03",
        "categoria": "variante",
        "descripcion": "todo en mayusculas",
        "pregunta": "INGRESOS",
        "estado": 200,
        "contiene": ["Monto total de ingresos"],
        "fuentes": ["schema.yml > fct_revenue.ingresos"],
    },
    {
        "id": "E-04",
        "categoria": "variante",
        "descripcion": "dia con tilde",
        "pregunta": "¿Qué día se registró?",
        "estado": 200,
        "contiene": ["Fecha del registro de ingreso"],
        "fuentes": ["schema.yml > fct_revenue.fecha"],
    },
    {
        "id": "E-05",
        "categoria": "variante",
        "descripcion": "dia con tilde, otra forma",
        "pregunta": "¿De qué día es el dato?",
        "estado": 200,
        "contiene": ["Fecha del registro de ingreso"],
        "fuentes": ["schema.yml > fct_revenue.fecha"],
    },
    {
        "id": "E-06",
        "categoria": "variante",
        "descripcion": "espacios de sobra",
        "pregunta": "   pasajeros   ",
        "estado": 200,
        "contiene": ["Cantidad de pasajeros transportados"],
        "fuentes": ["schema.yml > fct_revenue.pasajeros"],
    },
    {
        "id": "E-07",
        "categoria": "compuesta",
        "descripcion": "origen y destino en una pregunta",
        "pregunta": "¿Qué significan origen y destino?",
        "estado": 200,
        "contiene": ["Ciudad de origen", "Ciudad de destino"],
        "fuentes": [
            "schema.yml > dim_routes.origen",
            "schema.yml > dim_routes.destino",
        ],
    },
    {
        "id": "E-08",
        "categoria": "fuera de alcance",
        "descripcion": "tema que el esquema no cubre",
        "pregunta": "¿Cuál es el SLA de carga del warehouse?",
        "estado": 200,
        "contiene": ["No encuentro esa informacion"],
        "fuentes": [],
    },
    {
        "id": "E-09",
        "categoria": "fuera de alcance",
        "descripcion": "cobertura por el chat (es otro endpoint)",
        "pregunta": "¿Qué columnas no están documentadas en dim_routes?",
        "estado": 200,
        "contiene": ["No encuentro esa informacion"],
        "fuentes": [],
    },
    {
        "id": "E-10",
        "categoria": "sin mezcla",
        "descripcion": "destino sin arrastrar origen",
        "pregunta": "¿Cuál es la ciudad de destino?",
        "estado": 200,
        "contiene": ["Ciudad de destino"],
        "no_contiene": ["origen"],
        "fuentes": ["schema.yml > dim_routes.destino"],
    },
    {
        "id": "E-11",
        "categoria": "error esperado",
        "descripcion": "pregunta vacia",
        "pregunta": "",
        "estado": 422,
        "contiene": ["entrada_invalida"],
    },
    {
        "id": "E-12",
        "categoria": "error esperado",
        "descripcion": "pregunta de 600 caracteres",
        "pregunta": LARGA,
        "estado": 422,
        "contiene": ["at most 500 characters"],
    },
    {
        "id": "E-13",
        "categoria": "control",
        "descripcion": "monto por jornada (palabras nuevas)",
        "pregunta": "¿Cuánto fue el monto vendido por jornada?",
        "estado": 200,
        "contiene": ["Monto total de ingresos"],
        "fuentes": ["schema.yml > fct_revenue.ingresos"],
    },
    {
        "id": "E-14",
        "categoria": "control",
        "descripcion": "personas en vez de pasajeros",
        "pregunta": "¿Cuántas personas viajaron?",
        "estado": 200,
        "contiene": ["Cantidad de pasajeros transportados"],
        "fuentes": ["schema.yml > fct_revenue.pasajeros"],
    },
]
