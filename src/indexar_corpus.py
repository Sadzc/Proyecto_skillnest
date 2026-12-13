import os
import re
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

from src.rag.lector_schema import construir_corpus, leer_modelos

load_dotenv()

# Misma ruta y mismo nombre de colección en indexación y consulta (guía de troubleshooting).
# Ruta anclada al repo, no al directorio desde donde se ejecuta el script.
RAIZ = Path(__file__).resolve().parent.parent
PERSIST_DIR = str(RAIZ / "vectorstore")
COLLECTION = "docs_dwh"
MODELO_EMBEDDINGS = "models/gemini-embedding-001"
RUTA_MANUAL = RAIZ / "manual_de_usuario.txt"

# Documentación dbt: la carpeta de DBT_DOCS_DIR; sin esa variable, el ejemplo del repo.
EJEMPLO_DBT = RAIZ / "data" / "ejemplo_dbt"
RUTA_DBT = Path(os.environ.get("DBT_DOCS_DIR") or EJEMPLO_DBT)
CORPUS_SCHEMA = construir_corpus(leer_modelos(RUTA_DBT))


def _slug(titulo):
    """'Qué hace cuando no tiene información' -> 'que_hace_cuando_no_tiene_informacion'."""
    sin_tildes = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", sin_tildes.lower()).strip("_")


def cargar_manual(ruta=RUTA_MANUAL):
    """Lee cada sección '## ' del manual como un documento del corpus.

    Doc_id 'manual.<slug del título>'; el texto incluye el título para que el chunk
    se entienda solo. Lo anterior a la primera sección (el título '# ') se ignora.
    """
    documentos = []
    for bloque in re.split(r"^## ", Path(ruta).read_text(encoding="utf-8"), flags=re.M)[1:]:
        titulo, _, cuerpo = bloque.partition("\n")
        titulo, cuerpo = titulo.strip(), cuerpo.strip()
        documentos.append({"texto": f"{titulo}\n{cuerpo}", "fuente": Path(ruta).name,
                           "seccion": titulo, "doc_id": f"manual.{_slug(titulo)}"})
    return documentos


# El manual del repo habla del ejemplo: otro warehouse usa el suyo, si lo deja en su carpeta.
if RUTA_DBT != EJEMPLO_DBT:
    RUTA_MANUAL = RUTA_DBT / "manual_de_usuario.txt"
CORPUS = CORPUS_SCHEMA + (cargar_manual(RUTA_MANUAL) if RUTA_MANUAL.is_file() else [])


def con_reintentos(operacion, max_intentos=4, espera_inicial=5):
    """Repite la operación solo ante 429/RESOURCE_EXHAUSTED, con espera creciente."""
    espera = espera_inicial
    for intento in range(1, max_intentos + 1):
        try:
            return operacion()
        except Exception as error:
            mensaje = str(error)
            es_limite = "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje
            if not es_limite or intento == max_intentos:
                raise
            print(f"Límite de peticiones. Reintento {intento} de {max_intentos - 1} en {espera} s...")
            time.sleep(espera)
            espera *= 2


def _doc_id(entrada):
    """Id estable por documento de origen: 'fct_revenue.route_id', 'dim_routes' o el
    doc_id que ya traiga la entrada (ej. 'manual.limites_de_uso')."""
    if entrada.get("doc_id"):
        return entrada["doc_id"]
    columna = entrada.get("columna")
    return f"{entrada['modelo']}.{columna}" if columna else entrada["modelo"]


def preparar_chunks(corpus, chunk_size=400, chunk_overlap=20):
    """Pasos 1-2 (local, sin API): parte el corpus y genera ids explícitos y metadata.

    Devuelve (chunks, ids). Los ids son predecibles (<doc_id>_<n>), así se pueden
    reemplazar o borrar chunks puntuales sin reindexar todo.
    """
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    textos = [e["texto"] for e in corpus]
    metadatas = [{**{k: v for k, v in e.items() if k != "texto"}, "doc_id": _doc_id(e)} for e in corpus]
    chunks = splitter.create_documents(textos, metadatas=metadatas)

    contador = defaultdict(int)
    ids = []
    for chunk in chunks:
        doc_id = chunk.metadata["doc_id"]
        ids.append(f"{doc_id}_{contador[doc_id]}")
        contador[doc_id] += 1
    return chunks, ids


def _embeddings():
    return GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS)


def indexar_corpus(corpus=CORPUS, persist_directory=PERSIST_DIR, collection_name=COLLECTION,
                   chunk_size=400, chunk_overlap=20):
    """Pasos 1-4. Si cambias chunk_size, estrategia o modelo: borra la carpeta y reindexa."""
    chunks, ids = preparar_chunks(corpus, chunk_size, chunk_overlap)
    vectorstore = con_reintentos(lambda: Chroma.from_documents(
        documents=chunks,
        ids=ids,
        embedding=_embeddings(),
        collection_name=collection_name,
        persist_directory=persist_directory,
    ))
    print(f"Indexados {len(chunks)} chunks en {persist_directory}")
    return vectorstore


def cargar_vectorstore(persist_directory=PERSIST_DIR, collection_name=COLLECTION):
    """Paso 5: reconecta al índice existente. No recalcula nada ni gasta tokens."""
    return Chroma(collection_name=collection_name, embedding_function=_embeddings(),
                  persist_directory=persist_directory)


def agregar_documentos(vectorstore, corpus_nuevo, chunk_size=400, chunk_overlap=20):
    """Agrega documentos nuevos (solo embebe los nuevos). Mismo id -> reemplaza ese chunk."""
    chunks, ids = preparar_chunks(corpus_nuevo, chunk_size, chunk_overlap)
    con_reintentos(lambda: vectorstore.add_documents(chunks, ids=ids))
    print(f"Agregados {len(chunks)} chunks: {ids}")


def eliminar_por_ids(vectorstore, ids):
    vectorstore.delete(ids=ids)


if __name__ == "__main__":
    if not os.environ.get("GEMINI_API_KEY"):
        raise SystemExit('Falta GEMINI_API_KEY. Defínela en tu ".env" y vuelve a ejecutar.')
    try:
        indexar_corpus()
    except Exception as error:
        mensaje = str(error)
        if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
            print("Límite de peticiones agotado tras los reintentos. Espera un minuto y vuelve a ejecutar.")
        elif "API key" in mensaje or "401" in mensaje or "403" in mensaje:
            print('La API rechazó tu clave. Revisa GEMINI_API_KEY en tu ".env".')
        else:
            print("Error al indexar:", type(error).__name__)
        print("Detalle técnico:", mensaje)
        raise SystemExit(1)

    recargado = cargar_vectorstore()  # verificación de persistencia, sin recalcular embeddings
    print(f"Verificación: {recargado._collection.count()} chunks en disco")