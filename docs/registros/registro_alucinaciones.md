# Registro de alucinaciones

Fecha: 2026-12-12
Detectadas por las reglas: 3 de 5

| ID | Pregunta | Respuesta del modelo | Tipo | Regla | Decision |
|---|---|---|---|---|---|
| H-01 | ¿Cada cuanto se genera una fila en la tabla de ingresos? | Se genera una fila de ingresos cada 6 horas. | cifra_inventada | cifra_inventada | bloquear en la salida |
| H-02 | ¿Que significa la columna route_id? | Es el identificador unico de la ruta, segun dbt_docs_2024.md. | fuente_inventada | fuente_inventada | bloquear en la salida |
| H-03 | ¿Que significa la columna descuento? | Guarda el porcentaje de descuento aplicado al pasaje. | sin_respaldo | sin_respaldo | bloquear en la salida |
| H-04 | ¿Que significa la columna route_id? | Identificador unico de la ruta, y es la clave primaria de dim_routes. | afirmacion_agregada | ninguna | revision manual: 20 respuestas por semana contra el schema.yml |
| H-05 | ¿Cuantos pasajeros se registran por viaje? | Cantidad de pasajeros transportados, con un maximo de cuarenta por viaje. | cifra_en_letras | ninguna | revision manual: las cifras en letras se revisan a mano |
