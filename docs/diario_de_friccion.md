# Diario de fricción del caso modelo (Bloque 44)

Proyecto seguido: clon de este repo con un README de seis líneas. Recorrido ejecutado con Claude Code.

| Nº | Qué pasó | Qué faltaba | Sección |
|----|----------|-------------|---------|
| 1 | El README de seis líneas no dice cómo instalar nada antes de `docker compose up`; para probar sin Docker no hay ningún paso de instalación | Instrucciones de instalación (venv, pip install) | Instalación |
| 2 | `pip install -r requirements.txt` deja el entorno sin pytest: `python -m pytest -q` responde "No module named pytest" | Mención de `requirements-dev.txt` o de cómo correr las pruebas | Pruebas |
| 3 | Con `requirements-dev.txt` instalado y sin clave, `pytest` se cae al recolectar `tests/test_enrutamiento.py` con un `ValidationError` de pydantic en vez de solo omitir esa prueba | Aviso de que sin clave falla la recolección, o una guarda en el código | Pruebas |
| 4 | Sin Docker no hay ningún comando de arranque en el README; al probar `uvicorn main:app --app-dir api` en modo real sin clave, `/salud` responde HTTP 503 (`"estado":"error"`), no un 200 amable | Comando de arranque sin Docker y aviso de que sin clave `/salud` da 503 | Cómo arrancar |
| 5 | `POST /consultas` con el campo `question` (en inglés) responde 422 `entrada_invalida` pidiendo el campo `pregunta` | El README no dice el nombre exacto del campo esperado | Cómo comprobar |
| 6 | `POST /consultas` con `pregunta` correcto pero sin clave responde 503 con código `modelo_no_disponible` | El README no explica ese error ni cómo resolverlo | Problemas frecuentes |
| 7 | `GET /modelos/modelo_fantasma/cobertura` responde 404 `no_encontrado`; el README no dice qué modelos existen (`fct_revenue`, `dim_routes`) | Lista de modelos válidos | Descripción |
| 8 | En modo simulado, la pregunta "¿Cuál es el margen de ganancia por ruta?" devuelve la descripción de `route_id` en vez de algo sobre margen, porque el modo simulado busca por palabras clave y "ruta" coincide | Aviso de esta limitación del modo simulado | Limitaciones |
| 9 | Arrancar una segunda instancia en el mismo puerto falla con `address already in use`, sin indicar cómo liberar el puerto | Instrucción de qué hacer si el puerto está ocupado | Problemas frecuentes |
| 10 | El README no menciona `PERMITIR_RESPALDO` ni ninguna variable de entorno; no hay sección de configuración | Sección de configuración con las variables disponibles | Configuración |
