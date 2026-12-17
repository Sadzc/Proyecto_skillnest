# Decisiones de arquitectura

Cada decisión dice qué se decidió, por qué, qué se descartó y qué cuesta. El README las resume;
aquí está el detalle. Un identificador no se reutiliza: si una decisión cambia, se marca como
reemplazada y se crea otra.

## D-01 RAG en vez de ajuste fino

- **Estado:** vigente
- **Contexto:** La documentación del data warehouse cambia y cada respuesta debe citar su fuente.
- **Decisión:** Se recuperan fragmentos del corpus y el modelo responde a partir de ellos
  (docs/diseno/decision_personalizacion.md).
- **Alternativas descartadas:** PEFT y ajuste fino completo: hay 12 ejemplos etiquetados, muy pocos,
  y cada cambio de la documentación exigiría reentrenar.
- **Costo:** Hay que mantener un índice y volver a indexar cuando cambia el corpus.

## D-02 Modelo real por omisión

- **Estado:** vigente
- **Contexto:** El asistente existe para responder con Gemini e índice, pero las pruebas no pueden
  depender de la red ni gastar cuota.
- **Decisión:** MODO_MODELO vale real por omisión; simulado se usa solo para pruebas, matriz y
  ejecución de extremo a extremo. En modo real sin clave el servicio responde 503, salvo que
  PERMITIR_RESPALDO=1.
- **Alternativas descartadas:** Simulado por omisión: el asistente parecería funcionar sin usar el
  modelo. Caer siempre al simulado sin avisar: ocultaría la falla.
- **Costo:** Sin clave, el arranque por omisión responde 503; y el modo simulado no demuestra cómo se
  comporta el modelo real.

## D-03 Un contrato en cada borde y errores uniformes

- **Estado:** vigente
- **Contexto:** La entrada del usuario no es de fiar y una falla debe poder diagnosticarse.
- **Decisión:** pydantic valida la pregunta, el nombre del modelo y las salidas de la cadena
  simulada; los errores tienen codigo y mensaje, y no repiten lo que envió el usuario.
- **Alternativas descartadas:** Validar solo en la ruta: un componente defectuoso pasaría datos malos
  al siguiente. Mensajes libres: cada ruta fallaría distinto.
- **Costo:** Hay que mantener los esquemas al día, y los detalles de validación de pydantic salen en
  inglés (ejemplo E-04 de docs/api.md).

## D-04 Defensa en capas, no solo un prompt

- **Estado:** vigente
- **Contexto:** Un solo filtro se evade y una instrucción en el prompt no obliga al modelo.
- **Decisión:** Se filtran la pregunta y los fragmentos y se limpia la salida; la cadena simulada
  además descarta la respuesta que no se apoya en los fragmentos.
- **Alternativas descartadas:** Solo instrucciones en el prompt: el modelo puede ignorarlas. Solo un
  filtro de entrada: una orden escondida en un fragmento lo atravesaría.
- **Costo:** Las reglas son patrones fijos y no ven una orden disfrazada ni una afirmación sutil
  (LIM-03, LIM-04, LIM-05).

## D-05 Tres contenedores: API, interfaz y frontend

- **Estado:** vigente
- **Contexto:** La interfaz y el frontend React son piezas de demostración y no deben poder tocar el
  modelo ni la clave.
- **Decisión:** api, interfaz y frontend son tres servicios de api/compose.yml; la interfaz y el
  frontend solo llaman a la API por la red interna.
- **Alternativas descartadas:** Una sola imagen: la interfaz heredaría el acceso a la clave. Una
  página servida por la API: no ejercitaría la red entre servicios.
- **Costo:** Una imagen más por cada interfaz y un arranque que espera a que la API esté sana.

## D-06 La referencia de la API se genera y se comprueba

- **Estado:** vigente
- **Contexto:** Un documento escrito a mano se desactualiza sin que nadie lo note.
- **Decisión:** docs/api.md se genera ejecutando ejemplos contra el servicio en modo simulado, y
  generar_api_md --comprobar avisa si está viejo.
- **Alternativas descartadas:** Escribirlo a mano. Usar solo /docs de FastAPI: no muestra casos,
  errores ni modelos de ejemplo.
- **Costo:** Cada operación nueva exige un ejemplo, la tabla de campos de /salud se mantiene a mano y
  los ejemplos no muestran respuestas del modelo real.
