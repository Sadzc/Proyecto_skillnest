"""Guardias de contrato entre componentes de la cadena (Bloque 39).

exigir() comprueba que un valor cumple el tipo esperado.
Si no cumple, lanza ContratoIncumplido nombrando al componente culpable.
"""

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError


class ContratoIncumplido(Exception):
    """Un componente entrego algo distinto de lo que prometio."""


class Fragmento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fuente: str
    texto: str


def exigir(tipo, valor, componente):
    """Comprueba que valor cumple el tipo o falla nombrando al culpable."""
    try:
        TypeAdapter(tipo).validate_python(valor)
    except ValidationError as error:
        problemas = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'valor'}: {e['msg']}"
            for e in error.errors()
        )
        mensaje = f"{componente} no cumple su contrato: {problemas}"
        raise ContratoIncumplido(mensaje) from None
