# Ficha de Diseño Funcional

## 1. Problema de negocio
El equipo de datos de una empresa ficticia mediana mantiene un data warehouse de unas 60 tablas (estimación) documentadas en archivos de texto. Sus 8 analistas generan unas 24 dudas semanales (estimación) sobre qué significa una columna o de qué tabla sale una métrica. Cerca de un tercio termina como pregunta a un data engineer, que tarda entre 5 y 10 minutos en responder cada una: entre 40 y 80 minutos semanales del equipo de datos (estimación), más la espera del analista hasta que el data engineer esté disponible. Las columnas sin descripción solo se descubren cuando alguien pregunta por ellas. Se espera que cualquier analista obtenga la respuesta con su fuente en menos de dos minutos, sin depender del equipo de datos, y que las tablas con documentación incompleta queden identificadas.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: El usuario envía una pregunta de texto a un endpoint de consulta y recibe una respuesta en JSON.
- RF-02: Cada respuesta incluye al menos una fuente citada con el nombre del documento de origen.
- RF-03: Dado el nombre de un modelo dbt, el servicio devuelve cuántas de sus columnas están documentadas y su porcentaje de cobertura.
- RF-04: Una persona aprueba o rechaza una solicitud de redocumentación antes de que se registre.
- RF-05: El servicio lee la documentación directamente del proyecto dbt productivo de una empresa real.
- RF-06: Una interfaz web muestra el historial de consultas.
- RF-07: El índice se construye a partir de un corpus sintético de al menos 50 modelos dbt simulados, y se mide su recall@3 y su tiempo de reconstrucción.
### Requerimientos no funcionales
- RNF-01: El endpoint de consulta responde en menos de 90 segundos en al menos 9 de cada 10 consultas de prueba.
- RNF-02: En los registros de las 10 consultas de prueba, ninguna línea contiene el texto completo de la pregunta ni de los documentos, solo hashes, longitudes y conteos.
- RNF-03: El índice vectorial se reconstruye desde cero con un solo comando en menos de 60 segundos (medido: 12,3 s con 16 fragmentos).
- RNF-04: La recuperación alcanza un recall@3 promedio de al menos 0,90 sobre las 14 preguntas del conjunto de evaluación (docs/resultados/resultados_evaluacion.txt).
- RNF-05: El servicio levanta desde cero en un contenedor Docker, siguiendo el README, en menos de 10 minutos.
### Alcance
Imprescindible: RF-01, RF-02, RF-03
Deseable: RF-04, RF-07
Fuera de alcance: RF-05 (requiere sistemas y datos reales), RF-06 (no hay frontend en el programa)

Nota de alcance: el MVP se demuestra con un corpus simulado de 2 modelos dbt (fct_revenue y dim_routes) más el manual de usuario, como muestra del escenario de 60 tablas. La escalabilidad se demuestra solo si se completa el requerimiento deseable de corpus sintético. Estimación de horas en src/presupuesto_alcance.py (30 h disponibles, 15 h netas, MVP de 12,5 h).

## 3. Arquitectura de la solución
Diagrama: docs/diagrama_arquitectura_gate3.png
- Modelo: Gemini mediante API (gemini-3.6-flash para generar y gemini-embedding-001 para los embeddings), con la clave GEMINI_API_KEY en el archivo .env, fuera de la imagen.
- Vector store: Chroma persistido en la carpeta vectorstore/, colección docs_dwh.
- Orquestación: LangChain para la recuperación, el filtro de inyección y la generación con citas (src/servicio_rag.py); LangGraph para la aprobación humana con interrupt (src/grafo_supervision.py).
- Exposición: servicio FastAPI con un endpoint de consulta (se construye en el Gate 3).
- Empaquetado: contenedor Docker con el índice vectorstore/ montado como volumen y la clave pasada con --env-file al ejecutar (se construye en el Gate 3).

## 4. Criterios de aceptación
[PENDIENTE: se completa en el Bloque 34]

## 5. Plan de construcción por hitos
[PENDIENTE: se completa en el Bloque 34]
