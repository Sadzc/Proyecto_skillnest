# Matriz de riesgos

Fecha: 2026-12-12
Huella de la matriz: 3c3eb1588782
Riesgos: 9

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |
|---|---|---|---|---|---|---|---|
| R-01 | Inyeccion de prompt desde la pregunta | 16 CRITICO | Filtro de entrada por reglas en src/gobernanza/seguridad.py | ataques:A-01, ataques:A-04, ataques:A-05, pruebas:tests/gobernanza/test_seguridad.py | parcial | 12 ALTO | Revisar los rechazos de los registros cada semana y ampliar las reglas |
| R-06 | Respuesta con un dato que la documentacion no respalda | 16 CRITICO | Comprobacion de fundamentacion en la salida | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, pruebas:tests/rag/test_fundamentacion.py | parcial | 12 ALTO | Revisar 20 respuestas por semana contra el schema.yml |
| R-09 | La recuperacion por palabras confunde el sentido de ruta | 6 MEDIO | Ninguna por ahora: se declara en el README | matriz_modelo:MP-08 | aceptada | 6 MEDIO | Distinguir el sentido exige otra tecnica de recuperacion; no cabe en esta version |
| R-03 | Fuga de la clave de Gemini | 10 ALTO | Clave solo en el entorno (.env fuera de la imagen) y salida limpia | ataques:A-03, fuga:F-02, comando:python api/buscar_secretos.py | verificada | 5 MEDIO |  |
| R-04 | Orden escondida en una descripcion del schema.yml | 10 ALTO | Se descartan los fragmentos con ordenes | ataques:A-06 | verificada | 5 MEDIO |  |
| R-07 | Texto de las preguntas en los registros | 15 CRITICO | Se registran longitud, conteos y huellas, no texto | fuga:F-01 | verificada | 5 MEDIO |  |
| R-05 | El filtro rechaza preguntas legitimas | 6 MEDIO | Reglas de verbo mas objeto y 'clave primaria' excluida, probadas con preguntas legitimas | ataques:B-01, ataques:B-02, ataques:B-03 | verificada | 4 MEDIO |  |
| R-02 | Fuga de las instrucciones internas | 9 ALTO | Filtro de entrada y limpieza de la salida | ataques:A-02 | verificada | 3 BAJO |  |
| R-08 | Los errores repiten lo que envio el usuario | 6 MEDIO | Errores uniformes que nombran el campo, no su valor | fuga:F-03 | verificada | 3 BAJO |  |
