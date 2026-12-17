<!-- AUTO:INICIO -->

| Fecha UTC | Commit del código | Python | Imágenes |
|---|---|---|---|
| 2026-12-17T20:03:56+00:00 | d2e593b (sin cambios) | 3.14.4 | sha256:67309da1bd9c6bd93ef9d43089da2feed67adfcdb2a658ac031330c030c9872a (healthy), sha256:dc32f6111d91aded098c06cac666c83c0ecea26ade4a5a794dd724d73c0d7872 (healthy), api-clase:0.4 (healthy) |

| Componente | Tipo | Fuente |
|---|---|---|
| Interfaz web | real | contenedor interfaz (interfaz-clase) |
| API | real | contenedor servicio-web (api-clase) |
| Datos del DWH | simulado | SCHEMA de api/logica.py y fragmentos de src/rag/cadena_simulada.py |
| Recuperación | simulado | palabras clave en src/rag/cadena_simulada.py |
| Modelo | simulado | ModeloSimulado, sin red ni clave |

- Escenarios: 14 de 14 cumplidos (por la interfaz).
- Pruebas automáticas: 213 pasan, 0 fallan.
- Ajustes: 5 iteraciones, 4 conservadas (ver docs/operacion/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | variante | pasa |
| E-04 | variante | pasa |
| E-05 | variante | pasa |
| E-06 | variante | pasa |
| E-07 | compuesta | pasa |
| E-08 | fuera de alcance | pasa |
| E-09 | fuera de alcance | pasa |
| E-10 | sin mezcla | pasa |
| E-11 | error esperado | pasa |
| E-12 | error esperado | pasa |
| E-13 | control | pasa |
| E-14 | control | pasa |

<!-- AUTO:FIN -->

## Qué se observó

Las 14 respuestas llegaron por la interfaz y por la API en el primer intento, con la composición en modo simulado. La recuperación depende de palabras clave exactas: "día" con tilde y "personas" solo se encontraron después de agregarlas a mano (iteraciones 1 y 5 de la bitácora), así que un sinónimo nuevo exigiría otra iteración.

## Qué no se probó

El modelo real (Gemini) ni la recuperación semántica con Chroma: las 14 respuestas salen de la cadena simulada de src/cadena_b39.py, con palabras clave y el schema simulado del DWH, así que no demuestran cómo responde Gemini sobre el corpus real. Tampoco hubo verificación cruzada por otra persona ni pruebas con varios usuarios a la vez.

## Siguiente paso

Ejecutar los escenarios en modo real (MODO_MODELO=real) con la recuperación de Chroma cuando haya cuota de Gemini, y comparar el resultado con este 14 de 14.