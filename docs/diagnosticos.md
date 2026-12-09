# Notas de diagnóstico — Bloque 39

## Cadena RAG separada en componentes

La cadena se separó en 4 componentes independientes + 2 piezas del servicio:

1. **recuperar(pregunta)** — Busca fragmentos relevantes del esquema DWH por palabras clave
2. **construir_prompt(pregunta, fragmentos)** — Arma el texto para el modelo con contexto + pregunta
3. **generar(modelo, prompt)** — Envía al modelo (Simulado o Gemini) y obtiene texto
4. **empaquetar(texto, fragmentos)** — Empaqueta respuesta + fuentes únicas como tupla
5. **configuración (api/config.py)** — Entorno, clave, modelo_configurado
6. **cobertura (api/logica.py)** — Cobertura de documentación de modelos dbt

## Test doubles

- **ModeloSimulado**: devuelve la primera línea del contexto. No usa red ni clave.
- **ModeloEspia**: registra los prompts recibidos. Sirve para verificar que la cadena construye el prompt correcto.

## Contratos

- **Fragmento**: modelo Pydantic 2 con `extra="forbid"` — rechaza campos inesperados.
- **exigir(tipo, valor, componente)**: valida con TypeAdapter. Si falla, lanza `ContratoIncumplido` nombrando al componente culpable.

## Defectos cubiertos

| Defecto | Descripción | Test que lo cubre |
|---------|------------|-------------------|
| D1 | Recuperación vacía no detectada | test_pregunta_desconocida_devuelve_vacio |
| D2 | Prompt sin contexto | test_prompt_sin_fragmentos |
| D3 | Modelo devuelve tipo incorrecto | test_exigir_tipo_incorrecto_lanza |
| D4 | Fuentes duplicadas | test_no_repite_fuentes |
| D5 | Configuración sin clave | test_sin_clave_pedirla_falla_nombrando_la_variable |
