import logging
import os
import uuid

# Dato sensible de prueba que NUNCA debe aparecer en los logs
CORREO = "ana.perez@example.com"
PREGUNTA = "Cual es la politica de devoluciones? Mi correo es " + CORREO

# ===== ADAPTA ESTA SECCION A TU PROYECTO =====
from src.observabilidad.logging_rag import procesar_consulta
from src.rag.recuperacion import formatear_contexto, resolver_citas

PREGUNTA_DWH = "¿Qué significa la columna route_id? Mi correo es " + CORREO
CITA_INVALIDA = "Cita invalida / no encontrada"


def _retriever_y_modelo():
    if os.environ.get("GATE2_REAL") == "1":
        from langchain_google_genai import ChatGoogleGenerativeAI

        from src.indexar_corpus import cargar_vectorstore
        from src.rag.recuperacion import MODELO_LLM

        return (cargar_vectorstore().as_retriever(search_kwargs={"k": 3}),
                ChatGoogleGenerativeAI(model=MODELO_LLM))

    from langchain_chroma import Chroma
    from langchain_core.embeddings import DeterministicFakeEmbedding
    from langchain_core.language_models.fake_chat_models import FakeListChatModel

    from src.indexar_corpus import CORPUS, preparar_chunks

    chunks, ids = preparar_chunks(CORPUS)
    vectorstore = Chroma.from_documents(  # colección nueva por llamada: sin duplicados
        chunks, DeterministicFakeEmbedding(size=768), ids=ids,
        collection_name=f"gate2_test_{uuid.uuid4().hex[:8]}",
    )
    modelo = FakeListChatModel(responses=[
        "route_id es el identificador unico de la ruta y relaciona fct_revenue con dim_routes [1]."
    ])
    return vectorstore.as_retriever(search_kwargs={"k": 3}), modelo


def ejecutar_servicio(pregunta):
    """Corre tu flujo completo (recuperar, filtrar, generar, citar).
    Devuelve (respuesta, fuentes): el texto final y la lista de fuentes usadas."""
    retriever, modelo = _retriever_y_modelo()
    # La pregunta de la plantilla (devoluciones) no existe en tu corpus del DWH:
    # se usa una del DWH con el MISMO correo de prueba.
    _, mensaje = procesar_consulta(PREGUNTA_DWH, retriever, modelo)
    texto = mensaje.text if hasattr(mensaje, "text") else mensaje.content

    # recuperacion.py arma el mapa [N] -> fuente; procesar_consulta no lo devuelve, así que
    # se reconstruye con el mismo retriever (los callbacks no se pasan: no ensucia los logs).
    _, citas = formatear_contexto(retriever.invoke(PREGUNTA_DWH))
    resueltas = resolver_citas(texto, citas)
    fuentes = [f for f in resueltas.values() if f != CITA_INVALIDA]

    respuesta = texto
    if fuentes:
        respuesta += "\n\nFuentes:\n" + "\n".join(f"[{n}] {f}" for n, f in resueltas.items())
    return respuesta, fuentes


def crear_supervision():
    """Devuelve (app, entrada): tu grafo de supervisión humana (Bloque 32) ya compilado
    con checkpointer, y el estado inicial con la huella real del último prompt registrado."""
    from src.gobernanza.grafo_supervision import construir_grafo
    from src.gobernanza.registro_prompts import NOMBRE_PROMPT, construir_registro

    huella = construir_registro().ultima(NOMBRE_PROMPT)["huella"]
    return construir_grafo(), {"huella_nueva": huella, "aprobado": False}
# ===== FIN DE LA SECCION A ADAPTAR =====


def test_1_pipeline_sin_excepciones():
    respuesta, _ = ejecutar_servicio(PREGUNTA)
    assert respuesta.strip(), "el servicio devolvio una respuesta vacia"


def test_2_respuesta_cita_fuente():
    respuesta, fuentes = ejecutar_servicio(PREGUNTA)
    assert fuentes, "el servicio no devolvio ninguna fuente"
    assert any(f in respuesta for f in fuentes), "la respuesta no menciona su fuente"


def test_3_logs_sin_contenido_crudo(caplog):
    with caplog.at_level(logging.DEBUG):
        ejecutar_servicio(PREGUNTA)
    texto_logs = " ".join(r.getMessage() + " " + str(r.__dict__) for r in caplog.records)
    assert CORREO not in texto_logs, "un dato sensible aparece en los logs"
    assert PREGUNTA not in texto_logs, "la consulta completa aparece en los logs"


def test_4_supervision_pausa_y_reanuda():
    from langgraph.types import Command
    app, entrada = crear_supervision()
    config = {"configurable": {"thread_id": "test-gate2"}}
    pausado = app.invoke(entrada, config=config)
    assert "__interrupt__" in pausado, "el grafo no se detuvo en el punto de supervision"
    final = app.invoke(Command(resume=True), config=config)
    assert "__interrupt__" not in final, "el grafo sigue pausado despues de reanudar"
    assert final["aprobado"] is True, "la decision no quedo registrada"