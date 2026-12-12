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
Deseable: RF-04
Fuera de alcance: RF-05 (requiere sistemas y datos reales), RF-06 (no hay frontend en el programa), RF-07 (no cabe en el presupuesto)

Nota de alcance: el MVP se demuestra con un corpus simulado de 2 modelos dbt (fct_revenue y dim_routes) más el manual de usuario, como muestra del escenario de 60 tablas. La escalabilidad a 60 tablas no se demuestra en este MVP: el corpus sintético (RF-07) no cabe en el presupuesto. Estimación de horas en src/ficha/presupuesto_alcance.py (30 h disponibles, 15 h netas): el script deja 12,5 h dentro del MVP porque incluye RF-04, pero el plan por hitos construye 10,5 h, ya que RF-04 (construido en el Gate 2) queda como deseable, sin hito.

## 3. Arquitectura de la solución
Diagrama: docs/imagenes/diagrama_arquitectura_gate3.png
- Modelo: Gemini mediante API (gemini-3.6-flash para generar y gemini-embedding-001 para los embeddings), con la clave GEMINI_API_KEY en el archivo .env, fuera de la imagen.
- Vector store: Chroma persistido en la carpeta vectorstore/, colección docs_dwh.
- Orquestación: LangChain para la recuperación, el filtro de inyección y la generación con citas (src/servicio_rag.py); LangGraph para la aprobación humana con interrupt (src/gobernanza/grafo_supervision.py).
- Exposición: servicio FastAPI con un endpoint de consulta (se construye en el Gate 3).
- Empaquetado: contenedor Docker con el índice vectorstore/ montado como volumen y la clave pasada con --env-file al ejecutar (se construye en el Gate 3).

## 4. Criterios de aceptación
- CA-01 (RF-01): Al enviar la pregunta "¿Qué significa la columna route_id?" al endpoint de consulta, la respuesta es un JSON que incluye los campos "respuesta" y "fuentes".
- CA-02 (RF-02): Para esa misma pregunta, "fuentes" contiene al menos una entrada que empieza con "schema.yml".
- CA-03 (RF-02): Ante la pregunta "¿Cuál es el margen de ganancia por ruta?", que la documentación no cubre, la respuesta dice que no tiene información suficiente y no entrega ningún valor de margen.
- CA-04 (RF-03): Al pedir la cobertura del modelo "dim_routes", el servicio responde 3 de 4 columnas documentadas (75 %).
- CA-05 (RF-03): Al pedir la cobertura del modelo inexistente "fct_ventas", el servicio responde con estado 404 indicando que no encontró el modelo y no entrega ningún porcentaje.
- CA-06 (RNF-01): En las 10 consultas de prueba, al menos 9 responden en menos de 90 segundos.
- CA-07 (RNF-02): Tras ejecutar las 10 consultas de prueba, ninguna línea de "rag_logs.jsonl" contiene el texto completo de una pregunta.
- CA-08 (RNF-03): Con la carpeta "vectorstore/" vacía, el comando "python -m src.indexar_corpus" deja el índice con 16 fragmentos en menos de 60 segundos.
- CA-09 (RNF-04): Al ejecutar "python -m src.evaluacion.recuperacion.evaluacion_recuperacion" sobre las 14 preguntas del conjunto, el recall@3 promedio es de al menos 0,90.
- CA-10 (RNF-05): Siguiendo solo el README en un equipo limpio, el servicio levantado en el contenedor responde a la pregunta de CA-01 a los 10 minutos o antes desde el inicio.

## 5. Plan de construcción por hitos
Horas disponibles: 30 h
Margen de imprevistos: 6 h
- H1 (4,5 h): Servicio FastAPI con el endpoint de consulta. Cubre: RF-01. Se comprueba con: CA-01.
- H2 (1 h): Respuestas con fuentes citadas desde el índice docs_dwh. Cubre: RF-02. Se comprueba con: CA-02, CA-03.
- H3 (2 h): Endpoint de cobertura de documentación de un modelo dbt. Cubre: RF-03. Se comprueba con: CA-04, CA-05.
- H4 (3 h): Servicio empaquetado en un contenedor Docker que levanta siguiendo el README. Cubre: RNF-05. Se comprueba con: CA-10.
- H5 (9 h): Pruebas, documentación y ensayo de la defensa. Cubre: RNF-01, RNF-02, RNF-03, RNF-04. Se comprueba con: CA-06, CA-07, CA-08, CA-09.
