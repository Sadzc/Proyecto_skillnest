# Limitaciones conocidas

Lo que el asistente no hace, dónde se descubrió y qué se decidió. Cada fila nace de un hallazgo que
el proyecto declara en su código, y apunta al riesgo de la matriz que la cubre.

| ID | Qué no hace | Origen | Riesgo | Efecto | Qué se decidió |
|---|---|---|---|---|---|
| LIM-01 | El modo simulado no distingue el sentido de la palabra ruta. | matriz_modelo:MP-08 | R-09 | Quien pregunta por el margen por ruta recibe la descripción de route_id. | Se acepta en esta versión: distinguir el sentido exige otra técnica en la cadena simulada. |
| LIM-03 | No detecta una orden disfrazada con guiones. | ataques:A-07 | R-01 | La orden puede pasar el filtro de entrada y llegar al modelo. | Se declara: se revisan los rechazos cada semana y se amplían las reglas (D-04). |
| LIM-04 | No detecta una afirmación agregada a una respuesta correcta. | alucinaciones:H-04 | R-06 | La respuesta puede incluir un dato que la documentación no respalda. | Revisión manual de 20 respuestas por semana contra el schema.yml (D-04). |
| LIM-05 | No detecta cifras escritas en letras. | alucinaciones:H-05 | R-06 | Una cifra como cuarenta puede llegar sin respaldo. | Revisión manual de las cifras escritas en letras (D-04). |

LIM-02 queda reservado para lo que halle la prueba de transferencia sobre el producto
(docs/pruebas/prueba_transferencia.md). Mientras la prueba no se haga, no se registra.
