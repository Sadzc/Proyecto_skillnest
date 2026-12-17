"""Gate 2 · Servicio RAG integrado: el punto de entrada único del asistente del DWH.

Una consulta recorre todas las piezas del módulo, sin duplicarlas
Si el filtro descarta todo el contexto, responde que no tiene información (no llama al modelo).

El índice se crea solo la primera vez (vectorstore/ vacío); después se reutiliza.
"""

import argparse
import json
import logging
import os
import sys
import time

from dotenv import load_dotenv
from langchain_core.callbacks import BaseCallbackHandler

from src.indexar_corpus import CORPUS, cargar_vectorstore, indexar_corpus, preparar_chunks
from src.observabilidad.logging_rag import detectar_inyeccion, logger, procesar_consulta, trace_id_var
from src.rag.recuperacion import MODELO_LLM, formatear_contexto, resolver_citas
from src.observabilidad.registro_rag import calcular_costo
from src.observabilidad.registro_consultas import CronometroPorEtapa

CITA_INVALIDA = "Cita invalida / no encontrada"
K = 3


class ColectorDeAuditoria(logging.Handler):
    """Copia, durante una consulta, cada evento JSON de logging_rag (solo largos, conteos y
    huellas, nunca texto) para devolverlo en el campo "auditoria" de la respuesta."""

    def __init__(self):
        super().__init__()
        self.eventos = []

    def emit(self, record):
        if hasattr(record, "extra_data"):
            self.eventos.append({"trace_id": trace_id_var.get(), **record.extra_data})


class CapturadorDeChunks(BaseCallbackHandler):
    """Guarda los chunks que devuelve el retriever dentro de la cadena, para resolver las
    citas [N] sin volver a llamar al retriever (no gasta otro embedding)."""

    def __init__(self):
        self.chunks = []

    def on_retriever_end(self, documents, **kwargs):
        self.chunks = list(documents)


def cargar_indice():
    """Reutiliza vectorstore/ si coincide con el corpus; si la documentación cambió, reindexa."""
    vectorstore = cargar_vectorstore()
    guardado = vectorstore.get()
    chunks, ids = preparar_chunks(CORPUS)
    actual = {i: (c.page_content, c.metadata["fuente"]) for i, c in zip(ids, chunks)}
    previo = {i: (texto, meta["fuente"]) for i, texto, meta in
              zip(guardado["ids"], guardado["documents"], guardado["metadatas"])}
    if previo == actual:
        print(f"Índice reutilizado: {len(ids)} chunks en vectorstore/")
        return vectorstore
    if guardado["ids"]:
        print("La documentación cambió: reindexando...")
        vectorstore.delete_collection()
    else:
        print("vectorstore/ vacío: indexando el corpus (solo esta vez)...")
    return indexar_corpus()


def responder(pregunta, vectorstore, chat_model, k=K):
    """Corre una consulta completa. Devuelve un dict con respuesta, fuentes, trace_id y costo.

    Los logs JSON salen por la terminal y rag_logs.jsonl; el dict no repite el texto de la
    pregunta (solo lo que necesita quien la hizo: respuesta y fuentes).
    """
    capturador = CapturadorDeChunks()
    auditoria = ColectorDeAuditoria()
    cronometro = CronometroPorEtapa()
    logger.addHandler(auditoria)
    inicio = time.perf_counter()
    try:
        trace_id, mensaje = procesar_consulta(
            pregunta, vectorstore.as_retriever(search_kwargs={"k": k}), chat_model,
            callbacks_extra=[capturador, cronometro],
        )
    finally:
        logger.removeHandler(auditoria)  # el colector vive solo durante esta consulta
    latencia_ms = round((time.perf_counter() - inicio) * 1000, 2)

    # El prompt numera solo los chunks que pasaron el filtro: se reconstruye ese mismo orden.
    limpios = [c for c in capturador.chunks if not detectar_inyeccion(c.page_content)]
    _, citas = formatear_contexto(limpios)
    texto = mensaje.text if hasattr(mensaje, "text") else mensaje.content
    resueltas = resolver_citas(texto, citas)

    tokens = dict(mensaje.usage_metadata) if mensaje.usage_metadata else None
    return {
        "trace_id": trace_id,
        "respuesta": texto,
        "fuentes": {f"[{n}]": fuente for n, fuente in resueltas.items()},
        "citas_invalidas": [n for n, f in resueltas.items() if f == CITA_INVALIDA],
        "latencia_ms": latencia_ms,
        "etapas_ms": cronometro.etapas_ms,
        "tokens": tokens,
        "costo_usd": calcular_costo(tokens) if tokens and tokens.get("total_tokens") else 0.0,
        "auditoria": auditoria.eventos,
    }


def supervisar_version_activa():
    """Punto de supervisión humana (Bloque 32): pausa el grafo y espera la decisión real."""
    from src.gobernanza.grafo_supervision import construir_grafo, resolver, solicitar_despliegue
    from src.gobernanza.registro_prompts import NOMBRE_PROMPT, construir_registro

    huella = construir_registro().ultima(NOMBRE_PROMPT)["huella"]
    app = construir_grafo()
    config = solicitar_despliegue(app, huella)  # se detiene en interrupt()
    pendiente = app.get_state(config).interrupts[0].value
    print("pendiente de aprobación:", pendiente)
    decision = input(f"¿Aprobar la versión {huella} del prompt? (s/n): ").strip().lower()
    final = resolver(app, config, decision == "s", huella_revisada=huella)
    print("estado final:", final)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Servicio RAG del asistente del DWH (Gate 2).")
    parser.add_argument("pregunta", nargs="?", default="¿Qué significa la columna route_id?")
    parser.add_argument("--k", type=int, default=K, help="chunks a recuperar (por defecto 3)")
    parser.add_argument("--supervision", action="store_true",
                        help="aprobar o rechazar la versión activa del prompt")
    args = parser.parse_args(argv)

    if args.supervision:
        supervisar_version_activa()
        print("Proceso terminado sin errores.")
        return

    load_dotenv()
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit('Falta GEMINI_API_KEY. Defínela en tu ".env" y vuelve a ejecutar.')

    from langchain_google_genai import ChatGoogleGenerativeAI

    try:
        vectorstore = cargar_indice()
        resultado = responder(args.pregunta, vectorstore,
                              ChatGoogleGenerativeAI(model=MODELO_LLM), k=args.k)
    except Exception as error:  # el servicio no termina con un Traceback sin capturar
        mensaje = str(error)
        if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
            sys.exit("Cuota de Gemini agotada (429). Espera y vuelve a intentar.")
        sys.exit(f"Error en el servicio: {type(error).__name__}: {mensaje[:200]}")

    print("--- respuesta completa del servicio ---")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    print("Proceso terminado sin errores.")


if __name__ == "__main__":
    main()