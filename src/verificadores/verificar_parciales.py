"""Verifica las 5 reglas de pruebas parciales PAR-1 a PAR-5 (Bloque 39).

Ejecutar:  python -m src.verificadores.verificar_parciales
"""

import ast
import pathlib

DIRECTORIO = pathlib.Path("tests")


def archivos_test():
    return sorted(DIRECTORIO.rglob("test_*.py"))


def funciones_test():
    nombres = []
    for archivo in archivos_test():
        arbol = ast.parse(archivo.read_text())
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test_"):
                nombres.append(nodo.name)
    return nombres


def pruebas_suficientes():
    funciones = funciones_test()
    return len(funciones) >= 15


def usa_monkeypatch():
    for archivo in archivos_test():
        texto = archivo.read_text()
        if "monkeypatch" in texto:
            return True
    return False


def test_dobles_presentes():
    cadena = pathlib.Path("src/rag/cadena_simulada.py")
    if not cadena.exists():
        return False
    texto = cadena.read_text()
    return "ModeloSimulado" in texto and "ModeloEspia" in texto


def contratos_existen():
    contratos = pathlib.Path("src/rag/contratos.py")
    if not contratos.exists():
        return False
    texto = contratos.read_text()
    return "ContratoIncumplido" in texto and "exigir" in texto


def diagnostico_existe():
    return pathlib.Path("src/rag/diagnostico.py").exists()


REGLAS = {
    "PAR-1": ("Al menos 15 funciones test_*", pruebas_suficientes),
    "PAR-2": ("Usa monkeypatch en al menos un test", usa_monkeypatch),
    "PAR-3": ("ModeloSimulado y ModeloEspia en cadena_simulada.py", test_dobles_presentes),
    "PAR-4": ("contratos.py con ContratoIncumplido y exigir", contratos_existen),
    "PAR-5": ("diagnostico.py existe", diagnostico_existe),
}


def main():
    total = len(REGLAS)
    ok = 0

    for clave, (descripcion, funcion) in sorted(REGLAS.items()):
        resultado = funcion()
        marca = "✓" if resultado else "✗"
        print(f"  {marca}  {clave}: {descripcion}")
        if resultado:
            ok += 1

    print(f"\nReglas cumplidas: {ok}/{total}")
    if ok < total:
        print("FALTA: hay reglas sin cumplir.")
        raise SystemExit(1)
    print("OK: todas las reglas de pruebas parciales cumplidas.")


if __name__ == "__main__":
    main()
