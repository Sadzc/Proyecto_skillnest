# Tareas con tecnologia que nunca usaste cuestan mas de lo que parece
FACTOR_NOVEDAD = 1.5
# Horas de laboratorio y evidencia que quedan en el modulo (AJUSTAR a tus horas reales)
HORAS_DISPONIBLES = 30
# Parte reservada para pruebas, documentacion y ensayo de la defensa
RESERVA_PRUEBAS_DOCS = 0.30
# Parte reservada para imprevistos
MARGEN_IMPREVISTOS = 0.20
CAPAS_OBLIGATORIAS = {"api", "rag", "contenedor"}

funcionalidades = [
    {"id": "RF-01", "horas": 3, "capa": "api",
     "nombre": "Endpoint de consulta con respuesta en JSON",
     "tipo": "imprescindible", "novedad": True, "sistema_real": False},
    {"id": "RF-02", "horas": 1, "capa": "rag",
     "nombre": "Respuesta con fuente citada desde el indice docs_dwh",
     "tipo": "imprescindible", "novedad": False, "sistema_real": False},
    {"id": "RF-03", "horas": 2, "capa": "otra",
     "nombre": "Cobertura de documentacion de un modelo dbt",
     "tipo": "imprescindible", "novedad": False, "sistema_real": False},
    {"id": "RNF-05", "horas": 3, "capa": "contenedor",
     "nombre": "Contenedor Docker que levanta el servicio siguiendo el README",
     "tipo": "imprescindible", "novedad": False, "sistema_real": False},
    {"id": "RF-04", "horas": 2, "capa": "otra",
     "nombre": "Aprobacion humana antes de registrar una redocumentacion",
     "tipo": "deseable", "novedad": False, "sistema_real": False},
    {"id": "RF-05", "horas": 8, "capa": "otra",
     "nombre": "Lectura del proyecto dbt productivo de una empresa real",
     "tipo": "deseable", "novedad": True, "sistema_real": True},
    {"id": "RF-06", "horas": 12, "capa": "otra",
     "nombre": "Interfaz web con historial de consultas",
     "tipo": "deseable", "novedad": True, "sistema_real": False},
    {"id": "RF-07", "horas": 4, "capa": "rag",
     "nombre": "Corpus sintetico de 50 modelos con recall@3 y tiempo medidos",
     "tipo": "deseable", "novedad": False, "sistema_real": False},
]


def horas_reales(f):
    return f["horas"] * (FACTOR_NOVEDAD if f["novedad"] else 1)


def presupuesto():
    neto = 1 - RESERVA_PRUEBAS_DOCS - MARGEN_IMPREVISTOS
    return round(HORAS_DISPONIBLES * neto, 2)


def recortar(lista):
    limite = presupuesto()
    usado = 0.0
    dentro, fuera = [], []
    orden = sorted(
        lista,
        key=lambda f: (f["tipo"] != "imprescindible", horas_reales(f)),
    )
    for f in orden:
        h = horas_reales(f)
        if f["sistema_real"]:
            fuera.append((f, "requiere datos o sistemas reales"))
        elif usado + h <= limite:
            dentro.append(f)
            usado += h
        else:
            fuera.append((f, "no cabe en el presupuesto"))
    return dentro, fuera, usado


def informe(lista):
    pedido = sum(horas_reales(f) for f in lista)
    dentro, fuera, usado = recortar(lista)
    print(
        f"Pedido: {pedido:.1f} h | Presupuesto: {presupuesto():.1f} h "
        f"({pedido / presupuesto():.1f} veces lo disponible)"
    )
    print(f"\nDENTRO DEL MVP ({usado:.1f} h):")
    for f in dentro:
        print(
            f"  {f['id']} {f['nombre']} [{f['capa']}, {horas_reales(f):.1f} h]"
        )
    print("\nFUERA DE ALCANCE:")
    for f, motivo in fuera:
        print(f"  {f['id']} {f['nombre']} -> {motivo}")
    faltantes = CAPAS_OBLIGATORIAS - {f["capa"] for f in dentro}
    if faltantes:
        print(
            "\nATENCION: capas obligatorias sin cubrir:",
            ", ".join(sorted(faltantes)),
        )
    else:
        print("\nLas tres capas obligatorias estan cubiertas.")
    imprescindibles_fuera = [
        f["id"] for f, motivo in fuera
        if f["tipo"] == "imprescindible" and motivo == "no cabe en el presupuesto"
    ]
    if imprescindibles_fuera:
        print(
            "ATENCION: imprescindibles fuera por presupuesto:",
            ", ".join(imprescindibles_fuera),
            "-> renegociar horas, estimacion o funcionalidad",
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Presupuesto de alcance del MVP")
    parser.add_argument("--horas", type=float, default=HORAS_DISPONIBLES,
                        help="horas disponibles (por defecto HORAS_DISPONIBLES)")
    parser.add_argument("--sin", nargs="*", default=[], metavar="ID",
                        help="ids a quitar de la lista, por ejemplo RNF-05")
    args = parser.parse_args()
    HORAS_DISPONIBLES = args.horas
    informe([f for f in funcionalidades if f["id"] not in args.sin])