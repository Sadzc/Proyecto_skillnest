# Plan de pruebas parciales — Bloque 39

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|------------|---------|--------|-------|---------|--------------------:|-----------|
| recuperar | pregunta (texto) | lista de {fuente, texto} | fragmentos escritos a mano | tests/parciales/test_recuperar.py | clave "texto" renombrada a "contenido" | sí |
| construir_prompt | pregunta + fragmentos | texto del prompt | fragmentos fijos | tests/parciales/test_prompt.py | quitar {contexto} del template | sí |
| generar (ModeloSimulado) | prompt (texto) | texto de respuesta | ModeloSimulado / ModeloEspia | tests/parciales/test_modelo.py | devolver dict en vez de str | sí |
| empaquetar | texto + fragmentos | (texto, fuentes) tupla | fragmentos con duplicados | tests/parciales/test_empaquetar.py | quitar filtro de duplicados | sí |
| configuración | variables de entorno | str / bool / excepción | monkeypatch | tests/parciales/test_config.py | quitar guard de clave vacía | sí |
| cobertura | nombre_modelo (texto) | dict con porcentaje / None | SCHEMA local | tests/parciales/test_cobertura.py | devolver modelo inexistente como vacío | sí |

## Resumen

- **35+ pruebas** en 8 archivos
- **3 niveles**: parcial (componente solo), par (dos componentes), cadena (todos)
- **0 pruebas requieren red o clave API**
- Verificadores: `python -m src.verificar_defectos` y `python -m src.verificar_parciales`
