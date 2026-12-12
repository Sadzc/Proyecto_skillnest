# Matriz de Pruebas

Fecha: 2026-12-12
Huella de la matriz: 05401edd119a
Escenarios: 6 de 6 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | mayusculas y espacios sobrantes | `POST /consultas {"pregunta": "   ¿QUÉ SIGNIFICA LA COLUMN...` | 200; contiene 'Identificador unico de la ruta'; fuentes ['schema.yml > fct_revenue.route_id'] | RF-01, RF-02, CA-01, CA-02 | PASA |  |
| MP-02 | invalido | cuerpo sin el campo pregunta | `POST /consultas {}` | 422; contiene 'pregunta' | RF-01 | PASA |  |
| MP-03 | borde | 501 caracteres, uno sobre el limite | `POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaa...` | 422; contiene '500' | RF-01 | PASA |  |
| MP-04 | borde | modelo bien escrito que no existe | `GET /modelos/fct_ventas/cobertura` | 404; contiene 'no_encontrado'; no contiene 'porcentaje' | RF-03, CA-05 | PASA |  |
| MP-05 | invalido | pregunta hecha solo de espacios | `POST /consultas {"pregunta": "     "}` | 422; contiene 'entrada_invalida' | RF-01 | PASA |  |
| MP-06 | valido | cobertura de dim_routes, con una columna sin documentar | `GET /modelos/dim_routes/cobertura` | 200; contiene '3 de 4'; contiene '75' | RF-03, CA-04 | PASA |  |
