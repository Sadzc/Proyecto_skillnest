"""Ejecuta la cadena paso a paso y muestra la forma de cada resultado.

Uso:
  python -m src.diagnostico "¿Que significa la columna route_id?"
"""

import sys

from src.cadena_b39 import (
    ModeloSimulado,
    construir_prompt,
    empaquetar,
    recuperar,
)


def forma(valor):
    if isinstance(valor, list):
        claves = sorted(
            {k for e in valor if isinstance(e, dict) for k in e}
        )
        return f"lista de {len(valor)} elemento(s), claves {claves}"
    if isinstance(valor, tuple):
        return f"tuple: {str(valor)[:45]!r}"
    return f"{type(valor).__name__}: {str(valor)[:45]!r}"


def paso(nombre, funcion, *args):
    try:
        resultado = funcion(*args)
    except Exception as error:
        print(f"FALLA {nombre} -> {type(error).__name__}: {error}")
        raise SystemExit(1)
    print(f"ok\t{nombre} -> {forma(resultado)}")
    return resultado


def main(pregunta):
    modelo = ModeloSimulado()
    fragmentos = paso("recuperar", recuperar, pregunta)
    prompt = paso(
        "construir_prompt",
        construir_prompt,
        pregunta,
        fragmentos,
    )
    texto = paso("generar", modelo.generar, prompt)
    paso("empaquetar", empaquetar, texto, fragmentos)


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "¿Que significa la columna route_id?")
