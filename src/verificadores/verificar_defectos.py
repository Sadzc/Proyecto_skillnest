"""Verifica que los defectos clasicos estan cubiertos por los tests (Bloque 39).

Ejecutar:  python -m src.verificadores.verificar_defectos
"""

import ast
import pathlib

DIRECTORIO = pathlib.Path("tests")

DEFECTOS = {
    "D1": {
        "nombre": "Recuperacion vacia no detectada",
        "patron": "test_pregunta_desconocida",
    },
    "D2": {
        "nombre": "Prompt sin contexto",
        "patron": "test_prompt_sin_fragmentos",
    },
    "D3": {
        "nombre": "Modelo devuelve tipo incorrecto",
        "patron": "test_exigir_tipo_incorrecto",
    },
    "D4": {
        "nombre": "Fuentes duplicadas",
        "patron": "test_no_repite_fuentes",
    },
    "D5": {
        "nombre": "Configuracion sin clave",
        "patron": "test_sin_clave",
    },
}


def buscar_funciones_test():
    nombres = set()
    for archivo in DIRECTORIO.rglob("test_*.py"):
        arbol = ast.parse(archivo.read_text())
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test_"):
                nombres.add(nodo.name)
    return nombres


def main():
    funciones = buscar_funciones_test()
    total = len(DEFECTOS)
    cubiertos = 0

    for clave, info in sorted(DEFECTOS.items()):
        encontrado = any(info["patron"] in f for f in funciones)
        marca = "✓" if encontrado else "✗"
        print(f"  {marca}  {clave}: {info['nombre']}")
        if encontrado:
            cubiertos += 1

    print(f"\nCobertura de defectos: {cubiertos}/{total}")
    if cubiertos < total:
        print("FALTA: hay defectos sin prueba.")
        raise SystemExit(1)
    print("OK: todos los defectos estan cubiertos.")


if __name__ == "__main__":
    main()
