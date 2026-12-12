# Revisión del alcance
Revisor: Sebastian Diaz (autorrevisión)
Fecha: 2026-11-30
Nota: las secciones 1 a 3 se terminaron el 2026-11-29 (commit del Bloque 33); las secciones 4 y 5, el 2026-11-30. Los dos hallazgos revisan la sección 2 con un día de distancia.

- Hallazgo 1 (criterio 2): RF-07 figura como deseable en la sección 2, pero src/ficha/presupuesto_alcance.py lo deja fuera porque no cabe en el presupuesto.
  Decisión: aceptado. Cambio: RF-07 pasa a "Fuera de alcance" con el motivo "no cabe en el presupuesto" y la nota de alcance ya no promete demostrar la escalabilidad.

- Hallazgo 2 (criterio 5): la nota de alcance dice "MVP de 12,5 h", pero el plan por hitos construye 10,5 h.
  Decisión: aceptado. Cambio: la nota explica que las 12,5 h del script incluyen RF-04 y que el plan construye 10,5 h porque RF-04 queda como deseable, sin hito.

Acierto: los criterios de los RNF reutilizan las cifras de la sección 2 (16 fragmentos, recall@3 de al menos 0,90, ya medido en 0,923 en docs/resultados/resultados_evaluacion.txt), así que se comprueban sin reinterpretar nada.