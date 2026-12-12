# Asistente de Documentación de Data Warehouse

Servicio RAG que responde preguntas sobre la documentación de un data warehouse (columnas, modelos
dbt y KPI), **citando la fuente de cada afirmación** y diciendo explícitamente cuando no tiene
información. Proyecto de la Especialización en Desarrollo con IA Generativa (Skillnest y Accenture).

Además de usarse desde la terminal, el servicio corre como API (FastAPI) con una interfaz web mínima en
contenedores: las instrucciones están en las secciones «Requisitos» a «Cómo detener», más abajo.

Ejemplos de preguntas: *¿qué significa la columna route_id?*, *¿cómo se calcula el ingreso por
pasajero?*, *¿qué columna del catálogo de rutas no está documentada?*

## 1. Cómo funciona

```text
pregunta
  -> retriever (Chroma persistido en vectorstore/, embeddings gemini-embedding-001, k=3)
  -> filtro de inyección de prompt (descarta chunks con patrones sospechosos)
     -> si no queda ningún chunk: "No tengo información suficiente..." (no se llama al modelo)
  -> prompt v2: roles system/human + contexto delimitado con <contexto> + instrucción de citar [N]
  -> gemini-3.6-flash
  -> citas [N] resueltas a su fuente (schema.yml > fct_revenue.route_id, manual_de_usuario.txt > ...)
logs JSON con el mismo trace_id en cada etapa + consumo de tokens + costo y latencia de la consulta
```

**Corpus (16 chunks, 2 fuentes):** 9 descripciones de `schema.yml` (modelos `fct_revenue` y
`dim_routes`) definidas en `src/indexar_corpus.py`, y las 7 secciones de `manual_de_usuario.txt`
(uso del asistente y definiciones de KPI), que se leen del archivo al indexar.

## 2. Instalación

Requisitos: **Python 3.10 o superior** (probado con 3.13 y 3.14), Git y una clave de la API de Gemini
([Google AI Studio](https://aistudio.google.com/apikey)).

```bash
git clone https://github.com/Sadzc/Proyecto_skillnest.git
cd Proyecto_skillnest
python3 -m venv venv
source venv/bin/activate          # Windows (PowerShell): .\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crea el archivo `.env` en la raíz copiando `.env.example`, y pega tu clave después del `=`:

```ini
GEMINI_API_KEY=
```

Comprueba que Git no lo sube: `git check-ignore .env` debe imprimir `.env`.

Todos los comandos de esta guía se ejecutan **desde la raíz del repositorio, con el venv activo**.

¿Primera vez con Python, Git o WSL? La [guía de instalación detallada](docs/guia_instalacion.md) explica paso a paso, para Windows, macOS, Linux y WSL, cómo instalar Python y Git, clonar el repositorio (con VS Code o la terminal), crear el entorno, configurar `.env` y resolver problemas frecuentes.

## 3. Puesta en marcha (de punta a punta)

```bash
python src/verificar_entorno.py      # versiones, GEMINI_API_KEY (sin imprimirla) e índice
python src/indexar_corpus.py         # crea vectorstore/ con los 16 chunks (solo la primera vez)
python src/servicio_rag.py "¿Qué significa la columna route_id?"
```

`indexar_corpus.py` gasta 16 llamadas de embeddings. Si después cambias `schema.yml` (el `CORPUS_SCHEMA`
del script) o `manual_de_usuario.txt`, vuelve a correrlo: los chunks tienen ids fijos
(`fct_revenue.route_id_0`, `manual.<sección>_0`), así que se actualizan sin duplicarse.
`servicio_rag.py` también indexa solo si encuentra `vectorstore/` vacío.

Forma de la salida de `servicio_rag.py` (ejemplo ilustrativo: los valores cambian en cada corrida;
los logs JSON de cada etapa se imprimen antes):

```json
{
  "trace_id": "trace-27bb9e9b",
  "respuesta": "route_id es el identificador único de la ruta ... [1] ... [2]",
  "fuentes": {"[1]": "schema.yml > fct_revenue.route_id", "[2]": "schema.yml > dim_routes.route_id"},
  "citas_invalidas": [],
  "latencia_ms": 58218.8,
  "tokens": {"input_tokens": 410, "output_tokens": 480, "total_tokens": 890},
  "costo_usd": 0.0019,
  "auditoria": [
    {"trace_id": "trace-27bb9e9b", "evento": "consulta_recibida", "pregunta_len": 35, "pregunta_hash": "225fae043487"},
    {"trace_id": "trace-27bb9e9b", "evento": "retriever_end", "n_documentos": 3, "huellas_docs": ["..."]},
    {"trace_id": "trace-27bb9e9b", "evento": "contexto_filtrado", "n_limpios": 3, "n_descartados": 0},
    {"trace_id": "trace-27bb9e9b", "evento": "consumo_llm", "input_tokens": 410, "output_tokens": 480}
  ]
}
Proceso terminado sin errores.
```

`citas_invalidas` lista los `[N]` que el modelo citó sin que exista ese chunk en el contexto.
`auditoria` es la traza de la consulta: un evento por etapa, todos con el mismo `trace_id`, sin el
texto de la pregunta ni de los documentos (solo largos, conteos y huellas).
Una respuesta tarda entre 30 y 150 segundos: gemini-3.6-flash usa tokens de razonamiento.

### Punto de supervisión humana

```bash
python src/servicio_rag.py --supervision
```

Antes de activar la versión del prompt registrada como última (`src/registro_prompts.py`), el grafo
de `src/grafo_supervision.py` se detiene en `interrupt()` y espera tu decisión (`s`/`n`). Solo con
`s` la versión se activa; con `n` se mantiene la anterior.

## 4. Pruebas

```bash
python -m pytest -v                                    # 62 pruebas, sin gastar API
python -m pytest tests/test_gate2.py -v                # los 4 criterios no compensables (simulado)
GATE2_REAL=1 python -m pytest tests/test_gate2.py -v   # los mismos 4 con vectorstore/ y Gemini real
python src/ensayo_gate2.py                             # ensayo funcional del pipeline completo
```

`tests/test_gate2.py` verifica: (1) el pipeline corre sin excepciones, (2) la respuesta cita su
fuente, (3) los logs no contienen la pregunta ni un correo de prueba, (4) la supervisión pausa y
reanuda con la decisión registrada. Usa siempre `python -m pytest` para correr con el Python del venv.

Las pruebas y el ensayo escriben en `rag_logs.jsonl`: revisa `git status` antes de un commit.

## 5. Evidencia por dimensión de la rúbrica del Gate 2

| Dimensión | Dónde está | Cómo se verifica |
|---|---|---|
| Pipeline RAG funcional (25 %) | `src/servicio_rag.py`, `src/indexar_corpus.py` (índice persistido, `agregar_documentos` / `eliminar_por_ids`) | Sección 3; `test_1` |
| Recuperación y citación (15 %) | `src/recuperacion.py` (`resolver_citas`), `src/evaluacion_recuperacion.py` | `docs/resultados/resultados_evaluacion.txt`: 14 preguntas propias, precisión@3 0,381, recall@3 0,923; `test_2` |
| Costo y latencia (10 %) | `src/registro_rag.py`, campos `latencia_ms`, `tokens` y `costo_usd` de `servicio_rag.py` | `registros_latencia_costo.jsonl` (corridas reales) |
| Personalización justificada (15 %) | `src/decision.py`, `docs/decision_personalizacion.md` | Matriz aplicada a mi caso: RAG 2, PEFT 1, fine-tuning 0 |
| Observabilidad y trazabilidad (15 %) | `src/logging_rag.py` (JSON, `trace_id`, callbacks, consumo) | `rag_logs.jsonl`; `docs/registro_ensayo_gate2.md` |
| Seguridad, versionado y gobernanza (20 %) | Filtro de inyección en `src/logging_rag.py`; `src/registro_prompts.py`; `src/grafo_supervision.py`; `src/matriz_riesgos.py` | `test_3`, `test_4`, `--supervision`; `matriz_riesgos.png` (6 riesgos) |

Autoevaluación con el promedio ponderado: `python src/autoevaluacion_gate2.py`.

## 6. Observabilidad y gobernanza

- **Logs (`rag_logs.jsonl` y terminal):** una línea JSON por etapa (`consulta_recibida`,
  `retriever_start/end`, `contexto_filtrado`, `documento_descartado_por_inyeccion`,
  `sin_contexto_confiable`, `llm_start/end`, `consumo_llm`), todas con el mismo `trace_id`. De la
  pregunta, los chunks y la respuesta solo se guardan **largo y huella** (sha256 truncado), nunca el
  texto. Verificación manual: `grep -i ana.perez rag_logs.jsonl` no debe imprimir nada después de
  correr `test_gate2.py`.
- **Registro de costo y latencia:** `registros_latencia_costo.jsonl` guarda `pregunta_id`, largo y
  huella de la pregunta, y la `prompt_huella` de la versión del prompt medida. Para medir de nuevo
  con el prompt activo: `python src/registro_rag.py` (4 consultas reales).
- **Inyección de prompt:** tres capas (roles separados, contexto delimitado como dato y filtro de
  patrones sobre `Document.page_content`).
- **Versionado de prompts:** `src/registro_prompts.py` registra cada versión con huella, autor,
  fecha y nota, y muestra el diff entre versiones.
- **Matriz de riesgos:** `python src/matriz_riesgos.py` ordena los riesgos por puntaje, comprueba
  que cada riesgo ALTO o CRÍTICO tenga un punto de supervisión y genera `matriz_riesgos.png`.

## 7. Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `src/servicio_rag.py` | Punto de entrada del servicio (consulta y supervisión) |
| `src/indexar_corpus.py` | Corpus, chunking, ids estables e índice persistido en Chroma |
| `src/recuperacion.py` | Contexto numerado y resolución de citas |
| `src/logging_rag.py` | Pipeline instrumentado: filtro, prompt v2, logs, consumo |
| `src/registro_prompts.py`, `src/grafo_supervision.py` | Versionado y supervisión humana |
| `src/evaluacion_recuperacion.py`, `src/evaluador_rag.py` | Precisión y recall (real y simulada) |
| `src/registro_rag.py`, `src/costos_rag.py` | Costo y latencia |
| `src/decision.py`, `src/dataset_tuning.py` | Decisión de personalización y dataset de casos |
| `src/verificar_entorno.py`, `src/preflight.py` | Chequeos previos sin gastar API |
| `src/ensayo_gate2.py`, `src/autoevaluacion_gate2.py` | Ensayo funcional y autoevaluación del Gate 2 |
| `api/main.py`, `api/logica.py`, `api/errores.py`, `api/esquemas.py` | API HTTP (FastAPI): endpoints, lógica y errores con formato común |
| `api/compose.yml`, `api/Dockerfile` | Composición de la API y la interfaz, y receta de la imagen de la API |
| `api/interfaz/main.py`, `api/interfaz/Dockerfile` | Interfaz web mínima que consulta la API |
| `api/config.py`, `api/buscar_secretos.py` | Lectura de variables de entorno y búsqueda de secretos |
| `api/verificar_stack.py`, `api/verificar_entrega.py` | Verificadores de la composición y de la entrega |
| `manual_de_usuario.txt` | Manual del asistente (segunda fuente del corpus) |
| `tests/` | Pruebas con pytest (`test_gate2.py` = criterios no compensables) |
| `docs/` | Decisiones, registros de ensayos y resultados de evaluación |
| `prompts/` | Banco de prompts y prueba de consistencia (Módulo 1) |

Otras piezas del curso que siguen en el repo: cliente de Gemini con reintentos (`src/cliente.py`,
`src/consumir_gemini.py`), pipeline de texto y métricas, cadenas y enrutamiento con LangChain, y el
agente con herramientas y aprobación humana (`src/agente_con_herramientas.py`, trazas en
`trazas_agente.jsonl`).

## 8. Límites conocidos

- El corpus es chico y está escrito a mano (2 modelos); todavía no lee `schema.yml` reales de dbt.
- Con k=3 y un solo chunk relevante por pregunta, la precisión@3 máxima posible es 0,33.
- El filtro de inyección usa patrones fijos: una inyección redactada de otra forma puede pasar.
- La supervisión usa `InMemorySaver`: una aprobación pendiente se pierde si el proceso se reinicia.
- Cuota diaria limitada del free tier de Gemini y respuestas de 30 a 150 segundos.
- `trazas_agente.jsonl` (agente del Bloque 23) guarda el texto de consultas de prueba, sin datos
  personales; el servicio RAG no guarda texto.
- La cadena simulada (`MODO_MODELO=simulado`, `src/cadena_b39.py`) recupera por palabras clave y no
  distingue el sentido: «¿Cuál es el margen de ganancia por ruta?» (la pregunta de CA-03) contiene
  «ruta» y recibe la descripción de `route_id` con su fuente, en vez de decir que no tiene la
  información. Escenario MP-08 de `docs/matriz_modelo.md`, clasificado como limitación.

## Requisitos

- Docker con Compose. Comprueba con `docker compose version`.
- Los puertos 8000 (API) y 8080 (interfaz) libres en tu equipo.
- Una clave de la API de Gemini ([Google AI Studio](https://aistudio.google.com/apikey)). Sin ella la
  solución arranca, pero las consultas responden un error 503.
- Opcional, para correr los verificadores: Python 3.10 o superior y las librerías de
  `requirements.txt` (sección 2).

## Configuración

1. Copia el archivo de ejemplo en la raíz del repositorio: `cp .env.example .env`
2. Completa los valores en `.env`. Ese archivo no se sube a git.

- `GEMINI_API_KEY` (secreto): clave de la API de Gemini. Puede quedar vacía: la solución arranca y
  `/salud` informa `"modelo": "sin clave"`; solo fallan las consultas.
- `ENTORNO` (configuración, no es secreto): `desarrollo` o `produccion`. Si falta, vale `desarrollo`.

La composición lee el `.env` de la raíz. Si lo cambias con la solución en marcha, recrea los contenedores
con `docker compose -f api/compose.yml up -d`: las variables se fijan al crearlos.

## Cómo arrancar

Desde la raíz del repositorio:

```bash
docker compose -f api/compose.yml up -d --build
```

Cuando termine, la solución queda en estas direcciones:

- API y su documentación: http://127.0.0.1:8000/docs
- Interfaz web: http://127.0.0.1:8080

El índice de documentos (`vectorstore/`) no viene en la imagen: se crea en la primera consulta y queda
guardado en un volumen de Docker. Esa primera consulta tarda más (indexa 16 fragmentos y luego el modelo
responde en 30 a 150 segundos).

## Cómo comprobar que funciona

1. `docker compose -f api/compose.yml ps` debe mostrar `api` e `interfaz` en `healthy`.
2. `curl -s http://127.0.0.1:8000/salud` debe responder
   `{"estado":"ok","entorno":"desarrollo","modelo":"configurado"}` (con `"sin clave"` si no hay clave).
3. Abre http://127.0.0.1:8080, escribe «¿Qué significa la columna route_id?» y pulsa Consultar: debe
   aparecer una respuesta con la fuente `schema.yml`.
4. Verificadores, desde la raíz y con el venv activo:
   - `python api/verificar_stack.py` levanta la composición, ejecuta los 14 casos y la detiene (sin eliminarla). Termina con
     «7 de 7 comprobaciones cumplidas». Sin clave en `.env`, V-01 y V-02 fallan porque llaman a Gemini.
   - `python api/buscar_secretos.py api-clase:0.3` debe terminar con «5 de 5 comprobaciones cumplidas».
   - `python api/verificar_entrega.py` revisa la entrega completa.

## Cómo detener

```bash
docker compose -f api/compose.yml stop
```

Los contenedores `servicio-web` e `interfaz` quedan detenidos, no eliminados: siguen en Docker Desktop y
`docker compose -f api/compose.yml start` los vuelve a encender. Para eliminarlos: `docker compose -f api/compose.yml down`
(el índice se conserva en el volumen) y, para borrar también el índice, `down -v`.

## Problemas frecuentes

| Síntoma | Qué hacer |
|---|---|
| `Bind for 0.0.0.0:8000 failed: port is already allocated` | Otro programa usa el puerto. Detenlo o cambia el número de la izquierda en `ports` de `api/compose.yml` |
| `/salud` dice `"sin clave"` | Es normal si `GEMINI_API_KEY` está vacía en `.env`. Si la definiste, recrea los contenedores con `docker compose -f api/compose.yml up -d` |
| Las consultas responden 503 `modelo_sin_configurar` | Falta `GEMINI_API_KEY` en `.env` |
| La interfaz responde 502 `api_no_disponible` | La API no está disponible: mira `docker compose -f api/compose.yml logs api` |
| La primera consulta tarda mucho | Es esperable: crea el índice y el modelo responde en 30 a 150 segundos |
| `Falta GEMINI_API_KEY` | Crea `.env` en la raíz con `GEMINI_API_KEY=...` |
| `ModuleNotFoundError` | Activa el venv y corre `python -m pip install -r requirements.txt` |
| La respuesta dice que no tiene información para todo | `vectorstore/` vacío o de otra colección: `python src/indexar_corpus.py` |
| `429` / `RESOURCE_EXHAUSTED` | Cuota de Gemini agotada: espera y vuelve a intentar |
| `Collection expecting embedding with dimension ...` | Cambiaste el modelo de embeddings: borra `vectorstore/` y reindexa |
| `pytest: command not found` o módulos que no aparecen | Usa `python -m pytest` con el venv activo |