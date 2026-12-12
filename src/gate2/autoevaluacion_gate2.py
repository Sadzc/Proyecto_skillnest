"""Gate 2 · Autoevaluación con la rúbrica (promedio ponderado + criterios no compensables).

Los puntajes son una estimación propia y honesta, con la evidencia que los respalda.
Los no compensables se confirman por separado, fuera del promedio.

Uso:  python -m src.gate2.autoevaluacion_gate2
"""


def promedio_ponderado(puntajes, pesos):
    return sum(puntajes[d] * pesos[d] for d in pesos)


pesos = {
    "pipeline_funcional": 0.25, "recuperacion_citacion": 0.15,
    "costo_latencia": 0.10, "personalizacion": 0.15,
    "observabilidad": 0.15, "seguridad_gobernanza": 0.20,
}

mi_puntaje = {
    # servicio_rag.py corre de punta a punta con índice persistido (16 chunks, 2 fuentes) y
    # actualización incremental por ids; corpus todavía chico y escrito a mano.
    "pipeline_funcional": 90,
    # citas [N] resueltas a su fuente y citas inventadas marcadas; precisión@3 0.381 y
    # recall@3 0.923 sobre 14 preguntas propias (docs/resultados/resultados_evaluacion.txt).
    "recuperacion_citacion": 80,
    # latencia y costo por consulta en servicio_rag.py y corridas reales en
    # registros_latencia_costo.jsonl; la generación tarda 30-150 s por los tokens de razonamiento.
    "costo_latencia": 80,
    # matriz de decisión aplicada a mi caso (src/laboratorio/tuning/decision.py) y decisión documentada con
    # cifras propias (docs/diseno/decision_personalizacion.md): RAG 2, PEFT 1, fine-tuning 0.
    "personalizacion": 85,
    # logs JSON con trace_id en cada etapa, consumo por consulta, solo largos y huellas.
    "observabilidad": 90,
    # filtro de inyección + camino sin contexto, versionado con huella, supervisión con
    # interrupt()/Command y matriz de 6 riesgos; el filtro es por patrones (regex) y la
    # supervisión vive en memoria (InMemorySaver).
    "seguridad_gobernanza": 80,
}

no_compensables = {
    # tests/test_gate2.py::test_1 (4 passed con GATE2_REAL=1) y servicio_rag.py sin Traceback
    "pipeline_corre_de_punta_a_punta": True,
    # test_2 + campo "fuentes" de servicio_rag.py
    "respuestas_citan_fuente": True,
    # test_3 + grep -i ana.perez rag_logs.jsonl sin resultados
    "logs_sin_contenido_crudo": True,
    # test_4 + python -m src.servicio_rag --supervision (pausa y retoma con s/n)
    "supervision_humana_funciona": True,
}

if __name__ == "__main__":
    print("suma de pesos:", round(sum(pesos.values()), 2))
    promedio = promedio_ponderado(mi_puntaje, pesos)
    todos_ok = all(no_compensables.values())
    print(f"promedio: {promedio:.1f}, no compensables OK? {todos_ok}")
    print("listo para entregar" if promedio >= 80 and todos_ok else "NO listo para entregar")
