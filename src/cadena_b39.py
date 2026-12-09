"""Cadena RAG separada en componentes para pruebas parciales (Bloque 39).

Cada componente tiene entrada y salida definidas. Se prueban por separado
sin red, sin clave y sin Docker. El ModeloSimulado reemplaza a Gemini.
"""

from src.contratos import Fragmento, exigir

# ── Datos del esquema del DWH (misma fuente que api/logica.py) ──

ESQUEMA = [
    {
        "fuente": "schema.yml > fct_revenue.route_id",
        "palabras": ("route_id", "ruta", "identificador"),
        "texto": "Identificador unico de la ruta.",
    },
    {
        "fuente": "schema.yml > fct_revenue.fecha",
        "palabras": ("fecha", "registro", "dia"),
        "texto": "Fecha del registro de ingreso.",
    },
    {
        "fuente": "schema.yml > fct_revenue.ingresos",
        "palabras": ("ingreso", "monto", "revenue"),
        "texto": "Monto total de ingresos del dia.",
    },
    {
        "fuente": "schema.yml > fct_revenue.pasajeros",
        "palabras": ("pasajero", "cantidad", "transportado"),
        "texto": "Cantidad de pasajeros transportados.",
    },
    {
        "fuente": "schema.yml > dim_routes.origen",
        "palabras": ("origen", "ciudad", "sale"),
        "texto": "Ciudad de origen de la ruta.",
    },
    {
        "fuente": "schema.yml > dim_routes.destino",
        "palabras": ("destino", "llega",),
        "texto": "Ciudad de destino de la ruta.",
    },
]

SIN_INFORMACION = "No encuentro esa informacion en la documentacion del data warehouse."


# ── Componente 1: recuperar ──

def recuperar(pregunta):
    """Devuelve los fragmentos del esquema que sirven a la pregunta."""
    consulta = pregunta.lower()
    return [
        {"fuente": e["fuente"], "texto": e["texto"]}
        for e in ESQUEMA
        if any(palabra in consulta for palabra in e["palabras"])
    ]


# ── Componente 2: construir_prompt ──

def construir_prompt(pregunta, fragmentos):
    """Arma el texto que se le entrega al modelo."""
    contexto = "\n".join(f"- {f['texto']}" for f in fragmentos)
    return (
        "Responde solo con el contexto. Si no alcanza, dilo.\n"
        f"Contexto:\n{contexto}\n"
        f"Pregunta: {pregunta}"
    )


# ── Componente 3: generar (modelo simulado) ──

class ModeloSimulado:
    """Hace de modelo sin red ni clave: usa la primera linea del contexto."""

    def generar(self, prompt):
        _, _, resto = prompt.partition("Contexto:\n")
        contexto, _, _ = resto.partition("\nPregunta:")
        lineas = [
            ln[2:] for ln in contexto.splitlines() if ln[:2] == "- "
        ]
        return lineas[0] if lineas else SIN_INFORMACION


class ModeloEspia:
    """Guarda el prompt que recibe y devuelve una respuesta fija."""

    def __init__(self):
        self.prompts = []

    def generar(self, prompt):
        self.prompts.append(prompt)
        return "respuesta fija"


# ── Componente 4: empaquetar ──

def empaquetar(texto, fragmentos):
    """Devuelve el texto y los documentos, sin repetir."""
    fuentes = []
    for fragmento in fragmentos:
        if fragmento["fuente"] not in fuentes:
            fuentes.append(fragmento["fuente"])
    return texto, fuentes


# ── Cadena completa ──

def ejecutar(pregunta, modelo=None):
    """Ejecuta la cadena completa: recuperar -> prompt -> generar -> empaquetar."""
    modelo = modelo or ModeloSimulado()
    fragmentos = recuperar(pregunta)
    exigir(list[Fragmento], fragmentos, "recuperar")
    prompt = construir_prompt(pregunta, fragmentos)
    texto = modelo.generar(prompt)
    exigir(str, texto, "generar")
    return empaquetar(texto, fragmentos)
