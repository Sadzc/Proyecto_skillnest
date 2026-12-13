"""Bloque 45 - Genera docs/api.md ejecutando cada ejemplo contra la API en memoria.

Uso (desde la raiz del repo, con el venv activo):
    python -m src.documentacion.generar_api_md              # escribe docs/api.md
    python -m src.documentacion.generar_api_md --comprobar  # falla si no esta al dia

No usa red, clave ni cuota: los ejemplos corren en modo simulado, o en modo real sin
clave (que responde 503 antes de llamar a Gemini).
"""

import contextlib
import json
import os
import re
import sys
from pathlib import Path

for _carpeta in (".", "api"):
    if _carpeta not in sys.path:
        sys.path.insert(0, _carpeta)

from fastapi.testclient import TestClient

import logica
from main import app
from src.documentacion.ejemplos_api import EJEMPLOS, SALUD_CAMPOS

SALIDA = Path("docs/api.md")
BASE = "http://127.0.0.1:8000"
CORRECTA = "Respuesta correcta."
# Entorno fijo de cada ejemplo: asi el .env de quien genera no cambia el documento.
ENTORNO_BASE = {"MODO_MODELO": "simulado", "PERMITIR_RESPALDO": "0", "ENTORNO": "desarrollo"}
TRACE_ID = re.compile(r"\b(sim|resp|rech)-[0-9a-f]{12}\b")


def regla(esquema):
    """Resume las restricciones de un campo en una frase corta."""
    partes = []
    minimo, maximo = esquema.get("minLength"), esquema.get("maxLength")
    if minimo is not None and maximo is not None:
        partes.append(f"{minimo} a {maximo} caracteres")
    elif maximo is not None:
        partes.append(f"hasta {maximo} caracteres")
    if "pattern" in esquema:
        partes.append(f"formato `{esquema['pattern']}`")
    return ", ".join(partes) or "sin restriccion"


def esquema_de(spec, ref):
    return spec["components"]["schemas"][ref.rsplit("/", 1)[1]]


def curl(ej):
    if "json" not in ej:
        return f"curl -s {BASE}{ej['ruta']}"
    cuerpo = json.dumps(ej["json"], ensure_ascii=False)
    return (
        f"curl -s -X {ej['metodo']} {BASE}{ej['ruta']} \\\n"
        '  -H "Content-Type: application/json" \\\n'
        f"  -d '{cuerpo}'"
    )


def python_de(ej):
    """El mismo ejemplo en una linea de Python, que sirve en PowerShell."""
    url = f"{BASE}{ej['ruta']}"
    if "json" in ej:
        llamada = f"httpx2.post('{url}', json={ej['json']!r}, timeout=180)"
    else:
        llamada = f"httpx2.get('{url}')"
    return f'python -c "import httpx2; r = {llamada}; print(r.status_code, r.json())"'


@contextlib.contextmanager
def con_entorno(entorno):
    """Fija variables de entorno (None la quita) y las restaura al salir."""
    antes = {n: os.environ.get(n) for n in entorno}

    def fijar(valores):
        for nombre, valor in valores.items():
            if valor is None:
                os.environ.pop(nombre, None)
            else:
                os.environ[nombre] = valor

    fijar(entorno)
    try:
        yield
    finally:
        fijar(antes)


def condicion(ej):
    partes = [f"sin `{n}`" if v is None else f"con `{n}={v}`"
              for n, v in ej.get("entorno", {}).items()]
    if not partes:
        return None
    return f"Se obtiene arrancando el servicio {' y '.join(partes)}."


def ejecutar(cliente, ej):
    with con_entorno({**ENTORNO_BASE, **ej.get("entorno", {})}):
        r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"))
    return r.status_code, r.json()


def ruta_de(ruta):
    """/modelos/dim_routes/cobertura se documenta bajo su plantilla."""
    if re.fullmatch(r"/modelos/[^/]+/cobertura", ruta):
        return "/modelos/{nombre_modelo}/cobertura"
    return ruta


def seccion_ejemplo(cliente, ej):
    estado, cuerpo = ejecutar(cliente, ej)
    texto = json.dumps(cuerpo, ensure_ascii=False, indent=2)
    # El trace_id cambia en cada consulta: se deja fijo para poder comparar el documento.
    texto = TRACE_ID.sub(r"\1-<id-de-la-consulta>", texto)
    lineas = [f"#### {ej['id']}. {ej['titulo']}", ""]
    if frase := condicion(ej):
        lineas += [frase, ""]
    return lineas + [
        "```bash", curl(ej), "```", "",
        "En Windows PowerShell, o si prefieres Python:", "",
        "```", python_de(ej), "```", "",
        f"Respuesta: estado **{estado}**.", "",
        "```json", texto, "```", "",
    ]


def datos_extra(ruta):
    """Tablas que el contrato no trae y quien usa la API necesita."""
    if ruta == "/salud":
        lineas = ["**Campos de la respuesta**", "", "| Campo | Significado |", "|---|---|"]
        lineas += [f"| `{n}` | {t} |" for n, t in SALUD_CAMPOS.items()]
        return lineas + [""]
    if ruta.startswith("/modelos/"):
        lineas = ["**Modelos que existen (datos de ejemplo)**", "",
                  "| Modelo | Descripcion |", "|---|---|"]
        lineas += [f"| `{n}` | {d['descripcion'] or 'Sin descripción.'} |" for n, d in logica.SCHEMA.items()]
        return lineas + ["", "Cualquier otro nombre bien formado da 404.", ""]
    return []


def seccion_operacion(cliente, spec, metodo, ruta, op):
    lineas = [f"## {metodo.upper()} {ruta}", "", op["summary"].rstrip(".") + ".", ""]
    if op.get("description"):
        lineas += [op["description"], ""]
    for p in op.get("parameters", []):
        lineas += ["**Parametro de ruta**", "", "| Nombre | Regla | Descripcion |", "|---|---|---|",
                   f"| `{p['name']}` | {regla(p['schema'])} | {p.get('description', '')} |", ""]
    if "requestBody" in op:
        ref = op["requestBody"]["content"]["application/json"]["schema"]["$ref"]
        lineas += ["**Cuerpo (JSON)**", "", "| Campo | Regla | Descripcion |", "|---|---|---|"]
        lineas += [f"| `{n}` | {regla(e)} | {e.get('description', '')} |"
                   for n, e in esquema_de(spec, ref)["properties"].items()]
        lineas.append("")
    lineas += ["**Respuestas**", "", "| Estado | Significado |", "|---|---|"]
    for codigo, r in op["responses"].items():
        lineas.append(f"| {codigo} | {CORRECTA if codigo == '200' else r['description']} |")
    lineas += [""] + datos_extra(ruta) + ["**Ejemplos**", ""]
    for ej in EJEMPLOS:
        if ej["metodo"] == metodo.upper() and ruta_de(ej["ruta"]) == ruta:
            lineas += seccion_ejemplo(cliente, ej)
    return lineas


def seccion_errores(spec):
    campos = esquema_de(spec, "#/components/schemas/ErrorRespuesta")["properties"]
    lineas = ["## Formato de los errores", "",
              "Los errores 4xx y 5xx tienen esta forma, salvo el 503 de `/salud`, que "
              "devuelve los campos de estado.", "",
              "| Campo | Descripcion |", "|---|---|"]
    lineas += [f"| `{n}` | {e.get('description', '')} |" for n, e in campos.items()]
    return lineas + ["", "Los 500, 502 y 504 solo ocurren con una falla real del modelo: "
                     "no tienen ejemplo ejecutado.", ""]


def sin_ejemplos(spec):
    """Operaciones del servicio que ningun ejemplo ilustra."""
    cubiertas = {(ej["metodo"], ruta_de(ej["ruta"])) for ej in EJEMPLOS}
    return [f"{metodo.upper()} {ruta}"
            for ruta, metodos in spec["paths"].items()
            for metodo in metodos
            if (metodo.upper(), ruta) not in cubiertas]


def documento():
    cliente = TestClient(app, raise_server_exceptions=False)
    spec = app.openapi()
    lineas = [
        "# Referencia de la API", "",
        "Generado por `src/documentacion/generar_api_md.py`. No se edita a mano.", "",
        "Cada respuesta es la que el servicio devolvio al generar el documento, en modo "
        "**simulado** (`MODO_MODELO=simulado`), sin red ni clave. En modo real los estados y los "
        "campos son los mismos, pero el texto y las fuentes los produce Gemini y seran distintos. "
        "El `trace_id` cambia en cada consulta y aqui aparece reemplazado.", "",
        f"Direccion base: {BASE}", "",
    ]
    for ruta, metodos in spec["paths"].items():
        for metodo, op in metodos.items():
            lineas += seccion_operacion(cliente, spec, metodo, ruta, op)
    lineas += seccion_errores(spec)
    return "\n".join(lineas)


def main(argumentos):
    faltan = sin_ejemplos(app.openapi())
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    texto = documento()
    if "--comprobar" in argumentos:
        if not SALIDA.is_file() or SALIDA.read_text(encoding="utf-8") != texto:
            print(f"{SALIDA.as_posix()} esta desactualizado: "
                  "ejecuta python -m src.documentacion.generar_api_md")
            return 1
        print(f"{SALIDA.as_posix()} esta al dia con el servicio")
        return 0
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escrito {SALIDA.as_posix()}: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
