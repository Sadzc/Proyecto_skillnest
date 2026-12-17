# Guion de la defensa técnica

Duración: 8 minutos más preguntas. Se habla a 130 palabras por minuto; la demo se hace, no se lee.

## 1. Problema (1 min)

El escenario es una empresa ficticia mediana: unas 60 tablas documentadas en archivos de texto y
8 analistas. Estimamos unas 24 dudas por semana sobre qué significa una columna o de qué tabla sale
una métrica. Cerca de un tercio termina preguntando a un data engineer, que tarda entre 5 y 10
minutos en cada una. Construí un asistente que responde citando su fuente y mide qué columnas no
están documentadas. Lo más importante no es la velocidad: es que no invente. Esta versión es un
piloto: lee la documentación de un proyecto dbt, no se conecta a la base de datos.

## 2. Arquitectura (2 min)

El servicio es una API con FastAPI y tres operaciones: salud, consultas y cobertura de un modelo.
La interfaz y el frontend React corren cada uno en su contenedor y solo hablan con la API; los tres
arrancan con Docker Compose (D-05). Para usar otro proyecto dbt basta con indicar su carpeta de
archivos YAML: de ahí salen el índice y la cobertura.

Una pregunta pasa primero por un filtro de inyección. Después, Chroma recupera los tres fragmentos
más cercanos, que también se filtran. Gemini redacta la respuesta usando ese contexto y cita cada
fuente con un número, y al final se limpia la salida (D-04). Uso recuperación y no ajuste fino
porque la documentación cambia y cada respuesta debe tener fuente (D-01).

El modelo real es el comportamiento por omisión; el simulado sirve para probar sin red ni cuota, y
sin clave el servicio responde 503 en vez de fingir (D-02). Los errores tienen siempre la misma
forma (D-03) y la referencia de la API se genera ejecutando ejemplos (D-06). Hay 213 pruebas
automáticas.

## 3. Riesgos y límites (2 min)

La matriz tiene 9 riesgos. Dos siguen en nivel alto aunque tienen mitigación, y empiezo por ellos.

R-01, la inyección de instrucciones: el filtro rechaza los ataques que probé, pero una orden
disfrazada con guiones lo evade (LIM-03).

R-06, una respuesta con un dato que la documentación no respalda: en modo real la defensa es pedirle
al modelo que use solo el contexto y citar la fuente. La comprobación automática de fundamentación
solo se aplica en la cadena simulada, y ahí no ve una afirmación agregada (LIM-04) ni una cifra
escrita en letras (LIM-05). La matriz propone revisar 20 respuestas por semana.

Además, el modo simulado confunde el sentido de la palabra ruta (LIM-01). Como piloto, la API no
tiene autenticación y la prueba de instalación por otra persona sigue pendiente. En total hay 4
limitaciones registradas con su origen y lo que se decidió.

## 4. Demo (2 min)

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 La cobertura de un modelo
- PASO-4 Un error uniforme
- PASO-5 Un ataque rechazado
- PASO-6 Una pregunta que la documentación no cubre
- PASO-7 Una falla honesta sin clave

## 5. Cierre (1 min)

Lo que entrego es un piloto instalable: responde sobre la documentación de un proyecto dbt, cita de
dónde sale cada dato y dice cuando no lo sabe. Para llevarlo a una empresa faltaría autenticación,
probarlo con su documentación real y medir de nuevo la recuperación con sus preguntas. Lo que no
cambiaría es que el servicio falle a la vista antes que responder con algo inventado. Las decisiones
están escritas con sus alternativas y su costo. Quedo abierto a preguntas.

## Diapositivas

| N | Sección | Qué muestra |
|---|---|---|
| 1 | Problema | El costo estimado de hoy y el alcance del piloto |
| 2 | Arquitectura | Diagrama: tres contenedores y el camino de una pregunta |
| 3 | Arquitectura | Las 6 decisiones y su costo |
| 4 | Riesgos y límites | R-01 y R-06, y las limitaciones |
| 5 | Demo | Los siete pasos |
| 6 | Cierre | Qué falta para llevarlo a una empresa |
