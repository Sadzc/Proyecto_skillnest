# Bitácora de ajustes

## Línea de base y clasificación (Segmento 1)

| Escenario | Síntoma | Origen | Evidencia |
|---|---|---|---|
| E-04, E-05 | No responde ni cita | configuración (palabras clave) | `recuperar("¿Qué día se registró?")` -> lista de 0 elementos; la palabra clave es "dia" sin tilde |
| E-07 | Responde solo la mitad | configuración (prompt) | `recuperar("¿Qué significan origen y destino?")` -> 2 elementos; `generar` devuelve solo "Ciudad de origen de la ruta." (usa solo la primera línea) |
| E-10 | Mezcla origen con destino | configuración (palabras clave demasiado amplias) | `recuperar("¿Cuál es la ciudad de destino?")` -> 2 elementos (origen y destino), porque "ciudad" está entre las palabras de `dim_routes.origen` |
| E-11 | 422 en vez de 400 | escenario | `curl -si -X POST .../consultas -d '{"pregunta": ""}'` responde 422 con `{"codigo":"entrada_invalida",...}`; el contrato de la API ya cubre el caso, la expectativa estaba mal |

Línea de base: 8 de 12 (con E-11 corregido en el escenario). Pruebas: 114 passed. Duración de una corrida: ~0.86 s.

## Iteraciones

| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |
|---|---|---|---|---|---|---|
| 1 | E-04 y E-05: "día" con tilde no encuentra nada | configuración (palabras clave) | agregar "día" a las palabras de fct_revenue.fecha | 8 de 12 | 10 de 12 | conservar |
| 2 | E-07: la pregunta compuesta recibía solo el origen | prompt (instrucción) | pedir "todo el contexto" en INSTRUCCION | 10 de 12 | 11 de 12 | conservar |
| 3 | E-10: "ciudad" traía también el origen | configuración (palabras clave) | quitar "ciudad" de las palabras de dim_routes.origen | 11 de 12 | 12 de 12 | conservar |
| 4 | E-09: la cobertura por el chat respondía "no encuentro" | configuración (palabras clave) | agregar "dim_routes" a origen y destino | 12 de 12 | 11 de 12 | descartar |
| 5 | E-14 (control): "personas" no encuentra nada | configuración (palabras clave) | agregar "persona" a fct_revenue.pasajeros | 13 de 14 | 14 de 14 | conservar |

E-14 dejó de ser un control en cuanto se usó para ajustar. La próxima ronda necesita controles nuevos. Además, agregar palabras clave a mano no escala: en el modo real, la recuperación semántica con Chroma (`src/indexar_corpus.py`) es la palanca adecuada.
