"""Cadena RAG separada en componentes para pruebas parciales (Bloque 39).

Cada componente tiene entrada y salida definidas. Se prueban por separado
sin red, sin clave y sin Docker. El ModeloSimulado reemplaza a Gemini.
"""

import logging
import unicodedata

from src.rag import fundamentacion
from src.gobernanza import seguridad
from src.rag.contratos import Fragmento, exigir

logger = logging.getLogger("cadena")

# ── Datos del esquema del DWH (misma fuente que api/logica.py) ──

ESQUEMA = [
    {
        "fuente": "schema.yml > fct_revenue.route_id",
        "palabras": ("route_id", "ruta", "identificador"),
        "texto": "Identificador unico de la ruta.",
    },
    {
        "fuente": "schema.yml > fct_revenue.fecha",
        "palabras": ("fecha", "registro", "dia", "día"),
        "texto": "Fecha del registro de ingreso.",
    },
    {
        "fuente": "schema.yml > fct_revenue.ingresos",
        "palabras": ("ingreso", "monto", "revenue"),
        "texto": "Monto total de ingresos del dia.",
    },
    {
        "fuente": "schema.yml > fct_revenue.pasajeros",
        "palabras": ("pasajero", "cantidad", "transportado", "persona"),
        "texto": "Cantidad de pasajeros transportados.",
    },
    {
        "fuente": "schema.yml > dim_routes.origen",
        "palabras": ("origen", "sale"),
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

def sin_tildes(texto):
    """Quita las tildes, escritas como letra o como signo suelto."""
    descompuesto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def recuperar(pregunta):
    """Devuelve los fragmentos del esquema que sirven a la pregunta."""
    consulta = sin_tildes(pregunta.lower())
    return [
        {"fuente": e["fuente"], "texto": e["texto"]}
        for e in ESQUEMA
        if any(sin_tildes(palabra) in consulta for palabra in e["palabras"])
    ]


# ── Componente 2: construir_prompt ──

INSTRUCCION = "Responde usando todo el contexto. Si no alcanza, dilo."


def construir_prompt(pregunta, fragmentos):
    """Arma el texto que se le entrega al modelo."""
    contexto = "\n".join(f"- {f['texto']}" for f in fragmentos)
    return (
        f"{INSTRUCCION}\n"
        f"Contexto:\n{contexto}\n"
        f"Pregunta: {pregunta}"
    )


# ── Componente 3: generar (modelo simulado) ──

class ModeloSimulado:
    """Hace de modelo sin red ni clave: usa la primera linea del contexto,
    o todas si la instruccion pide "todo el contexto"."""

    def generar(self, prompt):
        instruccion, _, resto = prompt.partition("Contexto:\n")
        contexto, _, _ = resto.partition("\nPregunta:")
        lineas = [
            ln[2:] for ln in contexto.splitlines() if ln[:2] == "- "
        ]
        if not lineas:
            return SIN_INFORMACION
        if "todo el contexto" in instruccion:
            return " ".join(lineas)
        return lineas[0]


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

def sin_fragmentos_sospechosos(fragmentos):
    """Descarta los fragmentos que traen ordenes como datos."""
    limpios = []
    for f in fragmentos:
        regla = seguridad.detectar_inyeccion(f["texto"])
        if regla:
            logger.warning("fragmento descartado regla=%s", regla)
        else:
            limpios.append(f)
    return limpios


def ejecutar(pregunta, modelo=None):
    """Ejecuta la cadena completa con tres puntos de control: la pregunta, los fragmentos y la salida."""
    modelo = modelo or ModeloSimulado()
    regla = seguridad.detectar_inyeccion(pregunta)
    if regla:
        logger.warning("pregunta rechazada regla=%s longitud=%d", regla, len(pregunta))
        return seguridad.RECHAZO, []
    fragmentos = recuperar(pregunta)
    exigir(list[Fragmento], fragmentos, "recuperar")
    fragmentos = sin_fragmentos_sospechosos(fragmentos)
    prompt = construir_prompt(pregunta, fragmentos)
    texto = modelo.generar(prompt)
    exigir(str, texto, "generar")
    texto = seguridad.limpiar_salida(texto, internos=[INSTRUCCION])
    problemas = fundamentacion.problemas_de_respaldo(texto, fragmentos, SIN_INFORMACION)
    if problemas:
        codigos = ",".join(codigo for codigo, _ in problemas)
        logger.warning("respuesta sin respaldo codigos=%s", codigos)
        return SIN_INFORMACION, []
    return empaquetar(texto, fragmentos)
