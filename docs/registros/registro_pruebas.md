# Registro de pruebas de la API
Fecha: 2026-12-01
Servicio probado: http://127.0.0.1:8000 (cliente: httpx2)
Resultado: 14 de 14 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|---|
| V-01 | CA-01/CA-02: pregunta documentada, cita schema.yml | POST /consultas {"pregunta": "¿Qué significa la columna ... | 200 | 200 | PASA |
| V-02 | CA-03: pregunta que la documentacion no cubre | POST /consultas {"pregunta": "¿Cuál es el margen de gana... | 200 | 200 | PASA |
| V-03 | CA-04: cobertura de dim_routes | GET /modelos/dim_routes/cobertura | 200 | 200 | PASA |
| V-04 | comprobacion de salud | GET /salud | 200 | 200 | PASA |
| I-01 | falta el campo pregunta | POST /consultas {} | 422 | 422 | PASA |
| I-02 | pregunta vacia | POST /consultas {"pregunta": ""} | 422 | 422 | PASA |
| I-03 | pregunta solo con espacios | POST /consultas {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | pregunta de 600 caracteres | POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | pregunta con tipo incorrecto | POST /consultas {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | cuerpo que no es JSON valido | POST /consultas {"pregunta":  | 422 | 422 | PASA |
| I-07 | nombre de modelo mal formado | GET /modelos/Dim-Routes/cobertura | 422 | 422 | PASA |
| I-08 | CA-05: modelo que no existe | GET /modelos/fct_ventas/cobertura | 404 | 404 | PASA |
| I-09 | metodo no permitido | GET /consultas | 405 | 405 | PASA |
| I-10 | ruta que no existe | GET /ruta-inexistente | 404 | 404 | PASA |
