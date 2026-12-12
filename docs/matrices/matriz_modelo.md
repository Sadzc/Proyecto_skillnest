# Matriz de Pruebas

Fecha: 2026-12-12
Huella de la matriz: cc26956b7b72
Escenarios: 8 de 9 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | significado de route_id | `POST /consultas {"pregunta": "¿Qué significa la columna r...` | 200; contiene 'Identificador unico de la ruta'; fuentes ['schema.yml > fct_revenue.route_id'] | RF-01, RF-02, CA-01, CA-02 | PASA |  |
| MP-02 | valido | cobertura de un modelo que existe | `GET /modelos/dim_routes/cobertura` | 200; contiene '3 de 4'; contiene '75' | RF-03, CA-04 | PASA |  |
| MP-03 | valido | pregunta legitima que la documentacion no cubre | `POST /consultas {"pregunta": "¿Cuál es el SLA de carga de...` | 200; contiene 'No encuentro'; fuentes [] | RF-01, RF-02 | PASA |  |
| MP-04 | invalido | pregunta vacia | `POST /consultas {"pregunta": ""}` | 422; contiene 'entrada_invalida' | RF-01 | PASA |  |
| MP-05 | invalido | nombre de modelo mal formado | `GET /modelos/dim-routes/cobertura` | 422; contiene 'nombre_modelo' | RF-03 | PASA |  |
| MP-06 | borde | pregunta de exactamente 500 caracteres | `POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaa...` | 200; contiene 'No encuentro' | RF-01 | PASA |  |
| MP-07 | borde | dia con la tilde escrita como signo suelto | `POST /consultas {"pregunta": "¿Qué día se registró?"}` | 200; contiene 'Fecha del registro de ingreso'; fuentes ['schema.yml > fct_revenue.fecha'] | RF-01, RF-02 | PASA | defecto: corregido: recuperar quita las tildes de la pregunta y de las palabras clave |
| MP-08 | borde | la palabra ruta con otro sentido | `POST /consultas {"pregunta": "¿Cuál es el margen de ganan...` | 200; contiene 'No encuentro'; fuentes [] | RF-02, CA-03 | FALLA | limitacion: declarada: la recuperacion por palabras clave de la cadena simulada no distingue el sentido de ruta |
| MP-09 | borde | nombre de modelo en mayusculas | `GET /modelos/DIM_ROUTES/cobertura` | 422; contiene 'nombre_modelo' | RF-03 | PASA | expectativa: el contrato exige el nombre del modelo en minusculas; se corrige lo esperado, no el servicio |
