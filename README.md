# Asistente de Documentación de Data Warehouse

Servicio RAG que responde preguntas sobre la documentación de un data warehouse (columnas, modelos
dbt y KPI), **citando la fuente** y diciendo cuando no tiene información. Los datos son de ejemplo.
Proyecto de la Especialización en Desarrollo con IA Generativa (Skillnest y Accenture).

Se usa desde la terminal o como API con una interfaz web mínima. La API tiene tres operaciones,
documentadas en http://127.0.0.1:8000/docs cuando está arriba:

- `GET /salud`: dice si el servicio está listo y qué modelo atiende.
- `POST /consultas`: recibe `{"pregunta": "..."}` (3 a 500 caracteres) y devuelve `respuesta`,
  `fuentes` y `trace_id`.
- `GET /modelos/{nombre_modelo}/cobertura`: columnas documentadas de un modelo dbt (con el ejemplo:
  `fct_revenue` o `dim_routes`).

## Requisitos

- Para la composición: Docker con Compose. Comprueba con `docker compose version`.
- Los puertos 8000 (API), 8080 (interfaz) y 8081 (frontend React) libres.
- Para trabajar sin Docker: Git y Python 3.14 (la versión de la imagen). El mínimo que permiten las
  dependencias fijadas es Python 3.12.
- Para respuestas reales: una clave de la API de Gemini
  ([Google AI Studio](https://aistudio.google.com/apikey)). Sin clave se puede usar el modo simulado.

## Instalación para desarrollo

Clona el repositorio y entra en él:

```bash
git clone https://github.com/Sadzc/Proyecto_skillnest.git
cd Proyecto_skillnest
```

Desde la raíz del repositorio:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements-dev.txt
```

En Windows (PowerShell) la activación es `.\venv\Scripts\Activate.ps1`. El archivo
`requirements-dev.txt` incluye a `requirements.txt` y agrega pytest.
La [guía de instalación detallada](docs/guia_instalacion.md) explica el paso a paso por sistema
operativo.

## Configuración

1. Copia el archivo de ejemplo en la raíz: `cp .env.example .env`
2. Completa los valores en `.env`. Ese archivo no se sube a git.

- `GEMINI_API_KEY` (secreto): clave de la API de Gemini. Vacía por omisión; sin ella el modo real no
  atiende.
- `ENTORNO` (configuración): `desarrollo` o `produccion`. Por omisión, `desarrollo`.
- `MODO_MODELO` (configuración): `real` (por omisión, usa Gemini) o `simulado` (sin red ni clave,
  para pruebas y demostración).
- `PERMITIR_RESPALDO` (configuración): `1` permite que la cadena simulada responda cuando el modo es
  real y falta la clave. Por omisión, `0`.

- `DBT_DOCS_DIR` (configuracion): ruta absoluta de la carpeta con los YAML de tu proyecto dbt. Vacía
  por omisión, usa el ejemplo `data/ejemplo_dbt`. Si la carpeta trae un `manual_de_usuario.txt`, también
  se indexa. Con Docker, usa `docker compose --env-file .env -f api/compose.yml up -d --build`. El modo
  simulado responde siempre sobre el ejemplo: para tu warehouse usa el modo real.

Con Docker, la clave y el entorno se leen del `.env` de la raíz, pero **el modo y el respaldo no**:
`api/compose.yml` los toma de la terminal. Para cambiarlos, antepón la variable al comando
(`MODO_MODELO=simulado docker compose -f api/compose.yml up -d`; en PowerShell,
`$env:MODO_MODELO="simulado"` antes del comando).

## Cómo arrancar

Con Docker, desde la raíz (modo real; necesita la clave en `.env`):

```bash
docker compose -f api/compose.yml up -d --build
```

Con Docker sin clave (modo simulado):

```bash
MODO_MODELO=simulado docker compose -f api/compose.yml up -d --build
```

En modo real sin clave y sin respaldo, `/salud` responde 503, el contenedor de la API queda
`unhealthy` y la interfaz no arranca.

Sin Docker, solo la API, en modo simulado y con el venv activo:

```bash
MODO_MODELO=simulado python -m uvicorn main:app --app-dir api --port 8000
```

- API y su documentación: http://127.0.0.1:8000/docs
- Interfaz web (solo con Docker): http://127.0.0.1:8080
- Frontend React (solo con Docker): http://127.0.0.1:8081

En modo real, el índice (`vectorstore/`) se crea en la primera consulta: indexa el corpus (19 fragmentos con el ejemplo) y la
respuesta puede tardar de 30 a 150 segundos.

### Uso desde la terminal (modo real)

```bash
python -m src.verificar_entorno
python -m src.indexar_corpus
python -m src.servicio_rag "¿Qué significa la columna route_id?"
```

`src/indexar_corpus.py` gasta llamadas de embeddings; vuelve a correrlo si cambias el corpus o
`manual_de_usuario.txt`. Con `python -m src.servicio_rag --supervision`, el grafo de
`src/gobernanza/grafo_supervision.py` pide tu aprobación antes de activar la última versión del prompt.

## Cómo comprobar que funciona

1. Con Docker, `docker compose -f api/compose.yml ps` debe mostrar `api`, `interfaz` y `frontend` en `healthy`.
2. `curl -s http://127.0.0.1:8000/salud` debe devolver `"estado":"ok"`; `modelo_activo` dice quién
   responde (`real`, `simulado` o `respaldo`).
3. Esta consulta debe devolver una respuesta con una fuente que empieza por `schema.yml`:

```bash
curl -s -X POST http://127.0.0.1:8000/consultas -H "Content-Type: application/json" -d '{"pregunta": "¿Qué significa la columna route_id?"}'
```

4. Con Docker, abre http://127.0.0.1:8080, escribe esa pregunta y pulsa Consultar.
5. Con Docker, abre http://127.0.0.1:8081 y repite la misma prueba en el frontend React.

Verificadores, desde la raíz y con el venv activo:

- `python -m src.verificadores.verificar_readme`: contrasta este README con el proyecto.
- `python -m src.verificadores.probar_en_frio`: sigue este README sobre un clon limpio, sin clave ni Docker.
- `python api/verificar_stack.py`: levanta la composición, prueba los casos y la detiene. En modo real
  necesita la clave y gasta cuota de Gemini.
- `python api/buscar_secretos.py`: busca claves y secretos en el repositorio.
- `python api/verificar_entrega.py`: revisa la entrega; el criterio ENT-6 falla mientras no exista una
  verificación cruzada hecha por otra persona.

### Gate 3

- `python -m src.gate3.medir_guion`: compara `docs/defensa.md` con el proyecto.
- `python -m src.gate3.ensayo_demo`: ensaya la demo en modo simulado (puertos 8000 y 8001 libres);
  `--respaldo` escribe `docs/demo_respaldo.md`, `--comprobar` avisa si quedó viejo y `--real` usa Gemini.
- `python -m src.gate3.verificar_gate3`: calcula el puntaje y con `--escribir` guarda `docs/gate3.md`.
  `--con-docker` incluye los contenedores y `--real` prueba el servicio con Gemini.

## Pruebas

```bash
python -m pytest -q
```

No necesitan clave ni gastan cuota; las que requieren el modelo real se omiten. `tests/test_gate2.py`
cubre los cuatro criterios no compensables del Gate 2 (con el modelo real:
`GATE2_REAL=1 python -m pytest tests/test_gate2.py -v`). Las pruebas escriben en `logs/rag_logs.jsonl`:
revisa `git status` antes de un commit.

## Cómo funciona

En modo real:

```text
pregunta
  -> filtro de inyeccion sobre la pregunta
  -> retriever (Chroma en vectorstore/, embeddings gemini-embedding-001, k=3)
  -> filtro de inyeccion sobre los fragmentos (sin fragmentos limpios no se llama al modelo)
  -> prompt v2: roles system/human, contexto delimitado y citas [N]
  -> gemini-3.6-flash
  -> citas resueltas a su fuente y limpieza de la salida
```

Con el ejemplo, el corpus son 19 fragmentos de 3 documentos: 9 de `data/ejemplo_dbt/schema.yml` (modelos
`fct_revenue` y `dim_routes`), 3 de `data/ejemplo_dbt/calendario.yml` (modelo `dim_calendar`) y 7 secciones de
`manual_de_usuario.txt`. El modo simulado usa
`src/rag/cadena_simulada.py`, que recupera por palabras clave.

Cada consulta agrega una línea a `logs/consultas.jsonl` con la fecha, la pregunta, la latencia por
etapa, los tokens y el costo estimado. Los eventos de `logs/rag_logs.jsonl` comparten un `trace_id` y
guardan largos, conteos y huellas, no el texto de la pregunta.

Los diagramas de arquitectura y de flujo, y el porqué de `chunk_size`, `k` y el modelo, están en
`docs/arquitectura.md`.

## Decisiones técnicas

El detalle de cada una, con lo que se descartó y lo que cuesta, está en `docs/decisiones.md`.

- **D-01 · RAG en vez de ajuste fino.** La documentación cambia y cada respuesta debe citar su
  fuente. Cuesta mantener un índice y reindexar cuando cambia (`docs/diseno/decision_personalizacion.md`).
- **D-02 · Modelo real por omisión.** El asistente existe para responder con Gemini e índice; el modo
  simulado es solo para pruebas, matriz y ejecución de extremo a extremo, sin gastar cuota. Cuesta que
  sin clave el modo real responda 503, salvo que se permita con `PERMITIR_RESPALDO=1`.
- **D-03 · Un contrato en cada borde.** La entrada se valida con pydantic y los errores tienen una
  sola forma, sin repetir lo que envió quien consulta. Cuesta mantener los esquemas al día.
- **D-04 · Defensa en capas.** Se filtran la pregunta y los fragmentos y se limpia la salida, porque un
  solo prompt no basta. Las reglas son patrones fijos y pueden fallar en ambos sentidos.
- **D-05 · Tres contenedores.** La interfaz y el frontend React solo llaman a la API y no reciben la
  clave. Cuesta una imagen más por cada interfaz y esperar a que la API esté sana.
- **D-06 · Referencia de la API generada.** `docs/api.md` sale de ejecutar ejemplos contra el
  servicio y un comando avisa si está viejo. Los ejemplos corren en modo simulado.

## Limitaciones conocidas

Las verificadas, con su origen, efecto y decisión, están en `docs/limites/limitaciones.md`:

- **LIM-01.** El modo simulado no distingue el sentido: «¿Cuál es el margen de ganancia por ruta?»
  recibe la descripción de `route_id` (escenario MP-08 de `docs/matrices/matriz_modelo.md`).
- **LIM-03.** El filtro de inyección no detecta una orden disfrazada con guiones.
- **LIM-04.** No detecta una afirmación agregada a una respuesta correcta.
- **LIM-05.** No detecta cifras escritas en letras.

Otras condiciones conocidas:

- El corpus de ejemplo es chico y está escrito a mano. Se lee la documentación YAML de un proyecto
  dbt (`DBT_DOCS_DIR`); no se conecta a la base de datos y todavía no lee bloques `doc` de dbt.
- Con k=3 y un solo fragmento relevante por pregunta, la precisión@3 máxima posible es 0,33.
- La comprobación de fundamentación solo se aplica en la cadena simulada (`docs/matrices/matriz_riesgos.md`,
  riesgo R-06).
- El respaldo solo cubre la falta de clave; una cuota agotada responde 503.
- La supervisión usa `InMemorySaver`: una aprobación pendiente se pierde al reiniciar.
- La cuota diaria del plan gratuito de Gemini es limitada.
- `logs/trazas_agente.jsonl` guarda el texto de consultas de prueba del agente, sin datos personales.

## Referencia de la API y entrega

La referencia con ejemplos ejecutados está en `docs/api.md`. Para regenerarla y comprobarla, y
verificar la documentación:

```bash
python -m src.documentacion.generar_api_md
python -m src.documentacion.generar_api_md --comprobar
python -m src.documentacion.verificar_decisiones
python -m src.documentacion.verificar_transferencia
```

El último falla mientras la prueba de transferencia (`docs/pruebas/prueba_transferencia.md`) siga pendiente.
En Windows PowerShell usa `curl.exe` en vez de `curl`, o los ejemplos en Python de `docs/api.md`.
Con el ejemplo del repo solo existen los modelos `fct_revenue` y `dim_routes`.

## Evidencia del Gate 2

| Dimensión | Dónde está | Cómo se verifica |
|---|---|---|
| Pipeline RAG (25 %) | `src/servicio_rag.py`, `src/indexar_corpus.py` | `tests/test_gate2.py` |
| Recuperación y citas (15 %) | `src/rag/recuperacion.py`, `src/evaluacion/recuperacion/evaluacion_recuperacion.py` | `docs/resultados/resultados_evaluacion.txt` |
| Costo y latencia (10 %) | `src/observabilidad/registro_rag.py` | `logs/registros_latencia_costo.jsonl` |
| Personalización (15 %) | `src/laboratorio/tuning/decision.py` | `docs/diseno/decision_personalizacion.md` |
| Observabilidad (15 %) | `src/observabilidad/logging_rag.py` | `logs/rag_logs.jsonl`, `docs/registros/registro_ensayo_gate2.md` |
| Seguridad y gobernanza (20 %) | `src/gobernanza/registro_prompts.py`, `src/gobernanza/grafo_supervision.py`, `src/matriz/matriz_riesgos.py` | `docs/imagenes/matriz_riesgos.png` |

Autoevaluación: `python -m src.gate2.autoevaluacion_gate2`.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `api/` | API FastAPI, verificadores, `api/compose.yml` y `api/Dockerfile` |
| `api/interfaz/` | Interfaz web mínima (la que usa la composición) |
| `api/frontend/` | Interfaz React (servicio `frontend` de la composición) |
| `manual_de_usuario.txt` | Parte del corpus del RAG |
| `src/servicio_rag.py` | Punto de entrada del asistente |
| `src/indexar_corpus.py` | Indexación y corpus de `schema.yml` |
| `src/verificar_entorno.py` | Chequeo del entorno antes de correr |
| `src/rag/`, `src/llm/` | Recuperación, cadena, contratos y cliente de Gemini |
| `src/gobernanza/`, `src/observabilidad/` | Seguridad, prompts, supervisión, logs y costos |
| `src/evaluacion/`, `src/verificadores/` | Métricas y verificadores del proyecto |
| `src/matriz/`, `src/mitigaciones/`, `src/e2e/` | Matrices, mitigaciones y extremo a extremo |
| `src/documentacion/`, `src/ficha/`, `src/gate2/`, `src/gate3/` | Documentación generada, ficha, Gate 2 y Gate 3 |
| `src/laboratorio/` | Ejercicios del curso que no forman parte del servicio |
| `tests/` | Pruebas con pytest, agrupadas igual que `src/` |
| `data/` | Ejemplos de tuning (datos de ejemplo) |
| `docs/` | API, guía y decisiones; el resto agrupado por tipo |
| `logs/` | Registros JSONL de consultas, costos y agente |
| `prompts/` | Banco de prompts y prueba de consistencia |

## Cómo detener

```bash
docker compose -f api/compose.yml stop
```

Los contenedores `servicio-web`, `interfaz` e `interfaz-react` quedan detenidos, no eliminados;
`docker compose -f api/compose.yml start` los vuelve a encender. El API sin Docker se detiene con
Ctrl+C.

## Video de la demo

[skillnest_demostracion_proyecto](https://drive.google.com/file/d/1-5maPrg7eYuh4XzYYQmql3XXB5v7kxLj/view?usp=sharing)

## Problemas frecuentes

| Síntoma | Qué hacer |
|---|---|
| `port is already allocated` o `address already in use` | Detén el programa que usa el puerto (suele ser la composición: comando de «Cómo detener») |
| `api` queda `unhealthy` | Falta la clave en `.env`: agrégala o arranca en modo simulado |
| Las consultas responden 503 `modelo_no_disponible` | Falta `GEMINI_API_KEY` y el respaldo no está permitido |
| Las consultas responden 503 `modelo_sin_cuota` | Cuota de Gemini agotada: espera o usa el modo simulado |
| La interfaz responde 502 `api_no_disponible` | Mira `docker compose -f api/compose.yml logs api` |
| `ModuleNotFoundError` | Activa el venv, ejecuta desde la raíz e instala `requirements-dev.txt` |
| Todo responde sin información en modo real | Índice vacío: `python -m src.indexar_corpus` |
| `Collection expecting embedding with dimension` | Borra `vectorstore/` y reindexa |
