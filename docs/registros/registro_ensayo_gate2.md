# Registro del ensayo funcional - Gate 2

Fecha: 2026-11-28
Script: `python src/ensayo_gate2.py` (corpus real, embeddings y modelo simulados) y
`GATE2_REAL=1 python -m pytest tests/test_gate2.py -v` (índice persistido + gemini-3.6-flash).

## Lista de fallas frecuentes de la lección, revisada en mi pipeline

| Falla frecuente | Estado en mi proyecto |
|---|---|
| Filtro escrito contra `d.contenido` en vez de `Document.page_content` | No ocurre: `filtrar_documentos_sospechosos` (logging_rag.py) ya usa `page_content` desde el Bloque 31. El ensayo lo verifica con los Document reales del retriever. |
| trace_id que no se resetea entre consultas | No ocurre: `procesar_consulta` hace `trace_id_var.reset(token)` en el `finally`. Verificado con dos consultas seguidas: trace_id distintos y `None` al terminar. |
| Colección de Chroma reutilizada que duplica chunks | No ocurre: `indexar_corpus.py` usa ids fijos por chunk. Al reindexar sobre `vectorstore/` quedaron 16 chunks, no 23. |
| Filtro aplicado después de armar el prompt | No ocurre: la cadena es retriever -> filtro -> contexto -> prompt -> modelo. |
| Sin camino para `limpios` vacío | **Ocurría.** Ver hallazgo 1. |

## Hallazgos y correcciones

1. **Encontrado:** si el filtro de inyección descartaba todos los chunks recuperados, la cadena
   igual llamaba a Gemini con `<contexto></contexto>` vacío: una respuesta sin respaldo.
   **Corregido:** `construir_cadena` (logging_rag.py) corta antes del modelo, responde
   `RESPUESTA_SIN_CONTEXTO`, registra el evento `sin_contexto_confiable` y el consumo en 0 tokens.
   Verificado en el paso 4 del ensayo con un corpus cuyo único documento trae una inyección.
2. **Encontrado:** `src/registro_rag.py` guardaba el texto de cada pregunta en
   `registros_latencia_costo.jsonl` (texto plano).
   **Corregido:** guarda `pregunta_id`, `pregunta_len` y `pregunta_hash`; los 4 registros
   existentes se migraron sin llamar a la API.
3. **Encontrado:** `manual_de_usuario.txt` era un manual de una API de pagos que ningún script
   usaba, y `evaluador_rag.py` evaluaba preguntas sobre ese manual.
   **Corregido:** el manual pasó a ser el manual del asistente del DWH (7 secciones, con
   definiciones de KPI) y se indexa como segunda fuente; `evaluador_rag.py` y
   `evaluacion_recuperacion.py` usan sus ids reales.
4. **Encontrado:** `procesar_consulta` devuelve `(trace_id, AIMessage)` y el mapa `[N] -> fuente`
   vive en `recuperacion.py`: la respuesta trae `[1]` pero no dice a qué fuente apunta.
   **Corregido (segmento 3):** `src/servicio_rag.py` captura los chunks de la misma consulta
   (sin volver a llamar al retriever) y devuelve la respuesta junto con `fuentes` y
   `citas_invalidas`.
5. **Encontrado:** correr las pruebas agrega líneas a `rag_logs.jsonl`, porque `logging_rag.py`
   escribe a archivo en cada consulta. **Decisión:** revisar `git status` antes de cada commit.

## Resultado tras las correcciones

- `python src/ensayo_gate2.py`: las 5 verificaciones pasan.
- `GATE2_REAL=1 python -m pytest tests/test_gate2.py -v`: 4 passed en 160 s con Gemini real.
- `grep -i ana.perez rag_logs.jsonl`: sin resultados (el correo de prueba no quedó en los logs).
- `python src/evaluacion_recuperacion.py` (16 chunks, 14 preguntas): precisión 0,381, recall 0,923.
- `python -m pytest -v`: 62 passed.