"""Lee los archivos .yml de un proyecto dbt y entrega sus modelos y columnas.

Uso (desde la raíz del repo):  python -m src.rag.lector_schema data/ejemplo_dbt
Solo lee documentación: no se conecta a la base de datos ni llama a Gemini.
"""

import sys
from pathlib import Path

import yaml

IGNORAR = {"target", "dbt_packages", "venv", ".venv", "node_modules"}
TEXTO_DOC = "Su descripción está en un bloque doc de dbt, que este asistente todavía no lee."


def _descripcion(valor):
    """Texto limpio, o None si no hay descripción."""
    texto = " ".join(str(valor or "").split())
    if "{{" in texto:  # {{ doc('...') }}: está documentado, pero el texto vive en otro archivo
        return TEXTO_DOC
    return texto or None


def archivos_yml(carpeta):
    rutas = [r for r in Path(carpeta).rglob("*") if r.suffix in (".yml", ".yaml")]
    return sorted(r for r in rutas if not IGNORAR & set(r.relative_to(carpeta).parts))


def leer_modelos(carpeta):
    """{modelo: {"descripcion": str|None, "archivo": str, "columnas": {columna: str|None}}}"""
    if not Path(carpeta).is_dir():
        raise ValueError(f"no existe la carpeta de documentación: {carpeta}")
    modelos = {}
    for ruta in archivos_yml(carpeta):
        try:
            datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
        except (yaml.YAMLError, UnicodeDecodeError) as error:
            raise ValueError(f"no se pudo leer {ruta}: {type(error).__name__}") from error
        if not isinstance(datos, dict):
            continue
        for entrada in datos.get("models") or []:
            # En dbt_project.yml "models" es un diccionario: sus claves no son modelos.
            if not isinstance(entrada, dict) or not entrada.get("name"):
                continue
            modelo = modelos.setdefault(
                entrada["name"], {"descripcion": None, "archivo": ruta.name, "columnas": {}}
            )
            modelo["descripcion"] = modelo["descripcion"] or _descripcion(entrada.get("description"))
            for columna in entrada.get("columns") or []:
                nombre = columna.get("name")
                if nombre:
                    previa = modelo["columnas"].get(nombre)
                    modelo["columnas"][nombre] = previa or _descripcion(columna.get("description"))
    if not modelos:
        raise ValueError(f"no hay modelos dbt en los .yml de {carpeta}")
    return modelos


def _texto_modelo(nombre, descripcion):
    if not descripcion:
        return f"El modelo {nombre} existe pero no tiene descripción documentada."
    return descripcion if nombre in descripcion else f"El modelo {nombre}: {descripcion}"


def _texto_columna(modelo, columna, descripcion):
    if not descripcion:
        return (f"La columna {columna} en {modelo} existe en el modelo pero no tiene descripción "
                "documentada. Es una columna que requiere re-documentación.")
    if modelo in descripcion and columna in descripcion:
        return descripcion
    return f"La columna {columna} en {modelo}: {descripcion}"


def construir_corpus(modelos):
    """Entradas con la misma forma que CORPUS_SCHEMA, para indexar y citar."""
    corpus = []
    for nombre, datos in modelos.items():
        corpus.append({"texto": _texto_modelo(nombre, datos["descripcion"]),
                       "fuente": datos["archivo"], "modelo": nombre})
        vistos = set()
        for columna, descripcion in datos["columnas"].items():
            texto = _texto_columna(nombre, columna, descripcion)
            if texto in vistos:  # columnas con la misma descripción: un solo fragmento
                continue
            vistos.add(texto)
            corpus.append({"texto": texto, "fuente": datos["archivo"],
                           "modelo": nombre, "columna": columna})
    return corpus


def main(argv):
    if len(argv) != 1:
        print("Uso: python -m src.rag.lector_schema CARPETA")
        return 2
    try:
        modelos = leer_modelos(argv[0])
    except ValueError as error:
        print(f"Error: {error}")
        return 1
    for nombre, datos in modelos.items():
        columnas = datos["columnas"]
        faltan = [c for c, d in columnas.items() if not d]
        detalle = f" Sin descripción: {', '.join(faltan)}." if faltan else ""
        print(f"{nombre}: {len(columnas) - len(faltan)} de {len(columnas)} columnas documentadas.{detalle}")
    print(f"{len(construir_corpus(modelos))} fragmentos listos para indexar")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
