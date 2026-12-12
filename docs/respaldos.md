# Respaldos (Bloque 41)

Qué pasa cuando una pieza real no está disponible, y qué la reemplaza mientras tanto.

| Pieza incompleta | Respaldo | Contrato que cumple | Cómo se activa | Cómo se ve | Condición de retiro |
|---|---|---|---|---|---|
| Modelo real (Gemini, falta `GEMINI_API_KEY` o se agota la cuota) | Cadena simulada de `src/cadena_b39.py` (`ModeloSimulado`, recuperación por palabras clave) | `responder()` devuelve `(texto: str, fuentes: list[str], trace_id: str)`; sin contexto dice que no tiene información | `MODO_MODELO=real` + `PERMITIR_RESPALDO=1` + sin clave (o clave inválida/cuota agotada) → `respaldo.elegir_modelo()` devuelve `"respaldo"` | `/salud` informa `"modelo_activo": "respaldo"`; el `trace_id` de la consulta empieza por `resp-`; `docs/registro_ejecucion.md` anota la fila Modelo como `respaldo \| cadena simulada de src/cadena_b39.py, porque el modelo real no está disponible` | El modelo real responde con clave y cuota propias, **y** las pruebas de contrato del real (`tests/parciales/test_respaldo.py`, parametrizadas) pasan con `PROBAR_MODELO_REAL=1` |

Sin `PERMITIR_RESPALDO=1`, la falta de clave falla a la vista: `/consultas` responde 503 `modelo_no_disponible` y `/salud` responde 503 con `"modelo_activo": "ninguno"`. El respaldo nunca se activa en silencio: hay que pedirlo explícitamente con la variable de entorno, para no hacer pasar una respuesta simulada por una real sin que quien despliega lo sepa.
