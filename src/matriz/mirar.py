"""Bloque 42 · Muestra la respuesta de la API a una peticion, sin red (MODO_MODELO=simulado).

Uso (desde la raiz del repo):
    python -m src.matriz.mirar GET /modelos/dim_routes/cobertura
    python -m src.matriz.mirar POST /consultas '{"pregunta": "Hola?"}'
El cuerpo es JSON; admite escapes como \\u0301.
"""

import json
import sys

from src.matriz.ejecutar_matriz import abrir_cliente


def main(argumentos):
    if len(argumentos) < 2:
        print(__doc__)
        return 2
    metodo, ruta = argumentos[0].upper(), argumentos[1]
    cuerpo = None
    if len(argumentos) > 2:
        cuerpo = json.loads(argumentos[2])
    r = abrir_cliente().request(metodo, ruta, json=cuerpo)
    print(f"estado {r.status_code}")
    print(json.dumps(r.json(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
