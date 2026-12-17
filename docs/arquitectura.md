# Arquitectura y flujo de una consulta

## Arquitectura

```mermaid
flowchart LR
  U[Analista] -->|navegador :8080| W[interfaz<br/>contenedor web]
  U -->|navegador :8081| WR[frontend<br/>contenedor React]
  W -->|POST /consultas| A[servicio-web<br/>FastAPI :8000]
  WR -->|POST /consultas| A
  subgraph API[Contenedor de la API]
    A --> F[Filtro de inyección]
    F --> C[Cadena LCEL]
    C <--> V[(Chroma<br/>volumen vectorstore)]
    A --> L[(logs/consultas.jsonl<br/>volumen registros)]
  end
  D[Documentación dbt .yml<br/>y manual] --> V
  C <-->|embeddings y generación| G[API de Gemini]
  E[.env con la clave] -.->|al levantar| A
```

## Flujo de una consulta

```mermaid
flowchart TD
  P[POST /consultas] --> Val{Pydantic:<br/>3 a 500 caracteres}
  Val -->|no| E422[422 con formato de error común]
  Val -->|sí| F1{¿La pregunta trae<br/>una inyección?}
  F1 -->|sí| R[Rechazo, sin llamar al modelo]
  F1 -->|no| Ret[Retriever: embedding y 3 fragmentos]
  Ret --> F2{¿Quedan fragmentos<br/>limpios?}
  F2 -->|no| S[Responde que no tiene información]
  F2 -->|sí| Pr[Prompt: system + human<br/>contexto delimitado]
  Pr --> M[gemini-3.6-flash]
  M --> Ci[Citas a su fuente y limpieza de la salida]
  R --> Log[Línea en consultas.jsonl]
  S --> Log
  Ci --> Log
```

## Decisiones principales

| Decisión | Elección | Por qué | Qué cuesta o no cubre |
|---|---|---|---|
| Técnicas | RAG sobre una cadena LCEL | La documentación cambia y cada respuesta debe citar su fuente | Hay que reindexar cuando cambia |
| Agente | No se usa en el servicio | La consulta es siempre el mismo recorrido; no hay herramientas que elegir | El agente de `src/laboratorio/` es un ejercicio aparte |
| Modelo | `gemini-3.6-flash` | Comparación en `docs/diseno/decision-arquitectura.md` | Latencia y cuota gratuita limitada |
| `chunk_size` | 400 caracteres, solapamiento 20 | La entrada más larga del corpus de ejemplo tiene 341, así que ninguna definición queda cortada | No se compararon otros tamaños; con documentos largos habría que evaluarlo |
| `k` | 3 | Precisión 0,381 y recall 0,923 en las mismas 14 preguntas sobre 19 fragmentos (`docs/resultados/resultados_evaluacion.txt`). Con 16 fragmentos fueron 0,381 y 0,923 | Precisión 0,381: llegan fragmentos que no hacen falta |
| Herramientas | Ninguna en el servicio | No hacen falta para leer y citar documentación | No ejecuta consultas en la base de datos |

## Observabilidad

Cada consulta agrega una línea a `logs/consultas.jsonl` con la fecha, la pregunta (sin claves), el estado,
la latencia por etapa (recuperación, generación y total), los tokens de entrada y salida y el costo
estimado. El costo cuenta la generación, no los embeddings. `logs/rag_logs.jsonl` sigue guardando los
eventos de la cadena sin el texto de la pregunta.

Para verla con la app levantada:

```bash
docker compose -f api/compose.yml exec api tail -n 3 logs/consultas.jsonl
```
