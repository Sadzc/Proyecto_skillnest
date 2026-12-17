# Informe del Gate 3

Fecha: 2026-12-17
Modo: con Docker, servicio real
Huella de la evidencia: d020c62cf37b
Puntaje: 97.4 de 100 (umbral 60)
Nota: 6.8
Resultado: APRUEBA (puntaje de al menos 60 y ningun no compensable falla)

## Criterios

| ID | Criterio | Peso | Puntos | Evidencia |
|---|---|---|---|---|
| C1 | Problema, requerimientos y arquitectura | 10 | 10.0 | ficha 1/1, decisiones 7/7 |
| C2 | Funcionamiento end-to-end | 25 | 25.0 | frio 5/5, demo 8/8, stack 7/7, ejecucion 5/5 |
| C3 | Integracion IA, orquestacion y RAG | 15 | 15.0 | mitigaciones 18/18, ia 46/46 |
| C4 | Backend FastAPI y Docker | 15 | 14.5 | servicio 7/7, api_md 1/1, dockerfile 7/7, compose 6/7 |
| C5 | QA, pruebas y evaluacion de calidad | 10 | 10.0 | pytest 213/213, matriz 6/6, parciales 1/1 |
| C6 | Seguridad, riesgos y trazabilidad | 10 | 10.0 | riesgos 6/6, secretos 5/5, registro 6/6 |
| C7 | Documentacion tecnica | 5 | 2.9 | readme 8/8, transferencia 1/6 |
| C8 | Demo y defensa tecnica | 10 | 10.0 | guion 9/9, demo 8/8, respaldo 8/8 |

## No compensables

| ID | Criterio | Estado |
|---|---|---|
| NC-1 | La solucion se ejecuta de punta a punta en contenedores | cumple |
| NC-2 | El servicio expone endpoints funcionales y validados | cumple |
| NC-3 | La demo es en vivo sobre la solucion construida | lo confirma el evaluador |
| NC-4 | Sin credenciales ni datos reales en el repositorio ni en el corpus | cumple |

## Lo que confirma el evaluador

- NC-3: Que la demostracion corra en vivo, si se pide la defensa.
- NC-4: Que los datos del corpus sean simulados.

## Entregables

| Entregable | Archivos |
|---|---|
| Codigo y contenedor | api/Dockerfile, api/compose.yml, api/main.py |
| README tecnico | README.md |
| Matrices de prueba y riesgo | docs/matrices/matriz_pruebas.md, docs/matrices/matriz_riesgos.md |
| Demo | src/gate3/ensayo_demo.py, docs/demo_respaldo.md |
| Presentacion ejecutiva | docs/defensa.md |

## Lo que este informe no demuestra

- Que la presentacion o el video se hayan hecho: solo se mide el guion.
- Que el tiempo de la demo sea el de una persona real: es una estimacion.
- Que el modelo real responda igual cada vez ni en el mismo tiempo: con --real el servicio tardo entre 5 y 10 minutos segun el dia.
- Lo que solo confirma el evaluador (ver la seccion anterior).
- Lo que viva en los contenedores, si el modo fue sin Docker.
