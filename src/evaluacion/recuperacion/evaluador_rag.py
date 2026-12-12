# Evaluacion de la recuperacion: precision y recall promedio sobre un conjunto de casos.
# Python puro: no necesita librerias externas ni una API key
# (evaluar_recuperacion, la version real, solo se usa en el Segmento 3).

# 1. Conjunto de evaluacion: lista de diccionarios, uno por pregunta.
# Cada caso: la pregunta y el SET de ids de los chunks relevantes, etiquetados a mano
# leyendo el corpus (no el retriever). Los ids son los chunks reales del manual de usuario
# (manual_de_usuario.txt), tal como los genera preparar_chunks en indexar_corpus.py.
casos_evaluacion = [
    {"pregunta": "como se calcula el ingreso por pasajero",
     "ids_relevantes": {"manual.kpi_ingreso_por_pasajero_0"}},
    {"pregunta": "que hace el asistente si no tiene informacion",
     "ids_relevantes": {"manual.que_hace_cuando_no_tiene_informacion_0"}},
    {"pregunta": "quien aprueba la re-documentacion de una columna",
     "ids_relevantes": {"manual.re_documentacion_con_aprobacion_humana_0"}},
    {"pregunta": "como se suman ingresos y pasajeros por ruta",
     "ids_relevantes": {"manual.kpi_ingresos_y_pasajeros_por_ruta_0"}},
]


# 2. Metricas, con validaciones para listas vacias
def precision_at_k(ids_recuperados: list[str], ids_relevantes: set[str]) -> float:
    """Fraccion de los ids recuperados que son relevantes.
    Devuelve 0.0 si el retriever no devolvio ningun id."""
    if not ids_recuperados:
        return 0.0
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_recuperados)


def recall_at_k(ids_recuperados: list[str], ids_relevantes: set[str]) -> float | None:
    """Fraccion de los ids relevantes que se recuperaron.
    Devuelve None si el caso no tiene ids relevantes (no hay nada que recuperar)."""
    if not ids_relevantes:
        return None
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_relevantes)


def promediar(valores) -> float:
    """Promedio que ignora los None y evita dividir por cero."""
    validos = [v for v in valores if v is not None]
    return sum(validos) / len(validos) if validos else 0.0


def f1_score(precision: float, recall: float | None) -> float:
    """Media armonica de precision y recall: un solo numero para comparar
    configuraciones distintas de k o chunk_size. Devuelve 0.0 si el recall es None
    (caso sin ids relevantes) o si ambos valen 0."""
    if recall is None or (precision + recall) == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


# 3. Version real: corre cada caso contra el retriever de Chroma (gasta embeddings).
# Se usa en el Segmento 3; aqui solo queda definida.
def evaluar_recuperacion(retriever, casos, k=3):
    """Corre cada caso contra el retriever real y promedia precision y recall.
    Por cada pregunta guarda tambien los ids recuperados y su F1, para depurar."""
    resultados = []
    for caso in casos:
        chunks = retriever.invoke(caso["pregunta"])
        ids_recuperados = [c.id for c in chunks][:k]
        p = precision_at_k(ids_recuperados, caso["ids_relevantes"])
        r = recall_at_k(ids_recuperados, caso["ids_relevantes"])
        resultados.append({
            "pregunta": caso["pregunta"],
            "ids_recuperados": ids_recuperados,
            "precision": p,
            "recall": r,
            "f1": f1_score(p, r),
        })

    precision_promedio = promediar(x["precision"] for x in resultados)
    recall_promedio = promediar(x["recall"] for x in resultados)
    return resultados, precision_promedio, recall_promedio


# 4. Version simulada: reemplaza retriever.invoke por resultados fijos
ids_recuperados_por_pregunta = {
    "como se calcula el ingreso por pasajero":
        ["manual.kpi_ingreso_por_pasajero_0", "fct_revenue.pasajeros_0", "fct_revenue.ingresos_0"],
    "que hace el asistente si no tiene informacion":
        ["manual.limites_de_uso_0", "manual.que_cubre_el_asistente_0",
         "manual.como_hacer_preguntas_0"],
    "quien aprueba la re-documentacion de una columna":
        ["manual.re_documentacion_con_aprobacion_humana_0", "dim_routes.activa_0",
         "manual.limites_de_uso_0"],
    "como se suman ingresos y pasajeros por ruta":
        ["fct_revenue_0", "manual.kpi_ingresos_y_pasajeros_por_ruta_0", "fct_revenue.ingresos_0"],
}


def evaluar_recuperacion_simulada(casos, k=3):
    resultados = []
    for caso in casos:
        ids_recuperados = ids_recuperados_por_pregunta[caso["pregunta"]][:k]
        p = precision_at_k(ids_recuperados, caso["ids_relevantes"])
        r = recall_at_k(ids_recuperados, caso["ids_relevantes"])
        resultados.append({
            "pregunta": caso["pregunta"][:40],
            "precision": round(p, 3),
            "recall": r,
        })
    precision_promedio = promediar(x["precision"] for x in resultados)
    recall_promedio = promediar(x["recall"] for x in resultados)
    return resultados, round(precision_promedio, 3), round(recall_promedio, 3)


if __name__ == "__main__":
    resultados, p_prom, r_prom = evaluar_recuperacion_simulada(casos_evaluacion)
    for r in resultados:
        print(r)
    print("precision promedio:", p_prom)
    print("recall promedio:", r_prom)

    # 5. Casos borde: ya no lanzan ZeroDivisionError
    print()
    print(precision_at_k([], {"manual.limites_de_uso_0"}))
    print(recall_at_k(["manual.limites_de_uso_0"], set()))