# Evaluación — ATLAS Research Agent

**Estado:** procedimiento propuesto; la puntuación oficial todavía no existe ni se garantiza. Cualquier resultado deberá proceder de una ejecución real y quedar registrado.

## 1. Benchmark y reglas oficiales

- El curso evalúa **20 preguntas de nivel 1** extraídas del conjunto de validación de GAIA.
- La API oficial (`https://agents-course-unit4-scoring.hf.space`) expone `GET /questions`, `GET /random-question`, `GET /files/{task_id}` y `POST /submit`.
- La comparación es **Exact Match**: la respuesta debe coincidir exactamente con la esperada, respetando orden, separadores, singular/plural, unidades, precisión decimal, idioma y formato pedido.
- No se debe incluir el prefijo `FINAL ANSWER`, Markdown, explicaciones ni citas en `submitted_answer`.
- Puntuación mínima para superar el curso: **30 %**. Objetivo técnico: ≥ 60 %, aspiración ≥ 80 % si el modelo y las herramientas lo permiten. No se garantiza ninguna cifra.
- El envío requiere `username` (perfil OAuth de Hugging Face), `agent_code` (`https://huggingface.co/spaces/{SPACE_ID}/tree/main`) y `answers` (`[{"task_id", "submitted_answer"}]`).
- El Space debe ser público para que el enlace de código sea verificable.

## 2. Estrategia de respuesta y Exact Match

1. **Interpretar antes de investigar:** el agente identifica objetivo, restricciones y formato de respuesta.
2. **Selección dinámica:** el agente elige herramientas según la pregunta; no hay secuencia fija.
3. **Contraste de evidencias:** búsqueda web, visita de páginas, Wikipedia, archivos y cálculos; registro separado de fuentes en `evidence`.
4. **Validación:** el validador comprueba restricciones detectables (listas separadas por comas, orden, decimales, unidades, singular/plural, sí/no, idioma). Las reglas son conservadoras: si no hay certeza, no se impone restricción.
5. **Limpieza mínima:** solo `strip()` y normalización de espacios/saltos exteriores. No se pasa a minúsculas, no se elimina puntuación, no se convierten números ni unidades, no se quitan artículos.
6. **Higiene final:** se rechazan respuestas vacías, con `FINAL ANSWER`, Markdown, explicaciones o multilínea no solicitada. Si el control final falla, se permite un intento de recuperación acotado; si vuelve a fallar, la tarea queda `failed` y no se inventa respuesta.
7. **Evidencias separadas:** `evidence` guarda URLs, fragmentos, herramientas y ajustes; `submitted_answer` contiene solo la respuesta.

Ejemplo de preservación: si el agente responde `  PhD, 1998\n`, la respuesta enviable es `PhD, 1998`; no se altera la capitalización ni la puntuación.

## 3. Flujo de evaluación

```text
[Iniciar evaluación] → GET /questions (20) → por cada tarea pendiente:
    TaskContext → agente (smolagents) → herramientas → validación
    → guardar tasks/<task_id>.json (atómico) → actualizar progreso/tabla
[Reanudar] → reutiliza completed; running→pending; ejecuta pendientes
[Repetir forzado] → reejecuta tarea(s) conservando intento anterior
[Exportar] → JSON / CSV / XLSX (no envía)
[Enviar evaluación] → POST /submit (botón independiente, solo autenticado y con SPACE_ID)
→ mostrar score, correct_count, total_attempted, message, timestamp
```

- Las 20 preguntas se ejecutan siempre; el fallo de una no aborta las demás.
- Concurrencia 1 por defecto en CPU gratuito.
- `GET /files/{task_id}`: si devuelve 404, la herramienta devuelve error no reintentable y la tarea continúa; el estado queda registrado. (Ver `docs/PHASE1_RESEARCH.md`.)

## 4. Persistencia, reanudación y exportación

- Directorio: `ATLAS_RUN_DIR` (por defecto `.atlas/runs`).
- Por ejecución: `run.json`, `tasks/<task_id>.json`, `traces/<task_id>.jsonl`, `exports/`.
- Escritura atómica con archivo temporal + `os.replace`.
- Estados: `pending`, `running`, `completed`, `failed`, `cancelled`.
- La exportación incluye estado, respuesta, herramientas, duración, errores/reintentos, tokens y coste cuando existan; nunca secretos.
- Ejecutar y exportar **no** llaman a `POST /submit`.

## 5. Métricas por tarea

| Campo | Origen |
|---|---|
| `task_id`, `status` | Runner |
| `submitted_answer` | Salida limpia del agente o cadena vacía si falla |
| `evidence` | Herramientas y fuentes (separado de la respuesta) |
| `tools_used` | `step_callbacks` de `smolagents` |
| `steps`, `duration_s` | `RunResult` + reloj del runner |
| `errors`, `retries` | Herramientas, cliente GAIA y runner |
| `tokens_input`, `tokens_output` | `RunResult.token_usage` si el proveedor lo informa |
| `cost_usd` | Solo si hay tokens y precios configurados (`ATLAS_PRICE_INPUT_PER_MTOK`, `ATLAS_PRICE_OUTPUT_PER_MTOK`) |
| `attempts` | Historial de repeticiones forzadas |

Sin tokens o sin precios se muestra `no disponible`; no se estima como si fuera un dato real.

## 6. Estrategia de pruebas

- **Unitarias:** configuración, redacción, validación de formato, modelos (monkeypatch), usage/costes, store, exportación.
- **Integración:** runner con API y agente simulados; reanudación; repetición forzada; separación ejecutar/exportar/enviar; manejadores de la interfaz.
- **Contrato:** esquemas OpenAPI 0.1.0 con respuestas simuladas; preguntas, archivos 200/403/404, envío y puntuación.
- **Herramientas:** PDF, XLSX, CSV, TSV, ZIP, imágenes, audio y cálculo con archivos sintéticos; errores y límites.
- **Seguridad:** SSRF, path traversal, ZIP Slip/symlink/zip bomb, importaciones prohibidas, escape del ejecutor, prompt injection, redacción de secretos.
- **Conectividad:** timeouts, 429, 5xx con reintento, 404 sin reintento, reintentos agotados.
- **Normalización:** preservación de mayúsculas, puntuación, decimales, unidades, listas y orden.

Las pruebas automatizadas usan preguntas sintéticas y dobles; **no** consumen la API oficial ni proveedores de pago ni descargan el dataset GAIA con respuestas.

## 7. Procedimiento de evaluación oficial

1. Configurar secretos del Space: token del proveedor (`HF_TOKEN` o `ATLAS_API_KEY`), modelo, proveedor y, si aplica, precio por millón de tokens. Configurar modelo multimodal y transcriptor si se dispone de ellos.
2. Verificar que el modelo responde y soporta tool calling/code generation (prueba con pregunta sintética).
3. Reintentar `GET /files/{task_id}` para las 5 tareas con archivo y documentar el estado.
4. Comprobar OAuth en el Space.
5. Pulsar **Iniciar evaluación** y esperar a que las 20 tareas alcancen estado terminal. Si se interrumpe, pulsar **Reanudar**.
6. Revisar la tabla, exportar resultados y comprobar que no hay secretos.
7. Con autorización explícita, pulsar **Enviar evaluación**. Registrar en este documento la fecha, el modelo, el proveedor, la puntuación oficial y los aciertos/total devueltos por la API. No editar ni recalcular la puntuación.

## 8. Resultados

### Resultados oficiales (envío a la API)

| Fecha | Modelo / proveedor | Puntuación oficial | Aciertos / total | Notas |
|---|---|---|---|---|
| — | — | **pendiente de envío** | — | No hay resultado oficial todavía. El envío está pendiente porque Hugging Face devuelve HTTP 402 al crear un Space Gradio con `cpu-basic` sin suscripción PRO y el `agent_code` debe ser la URL pública del Space. No debe inventarse ninguna puntuación. |

### Ejecución local real (sin envío oficial)

Informe detallado: [`docs/RESULTS.es.md`](RESULTS.es.md) · [`docs/RESULTS.en.md`](RESULTS.en.md).

- **Fecha:** 2026-12-14 · **Reintento selectivo:** 2026-12-15 · **Run ID:** `20261214T225316Z-bfac555c`
- **Modelo:** OpenCode Go / `deepseek-v4.1-flash` (CodeAgent; `max_steps=20` y reintento de las 6 tareas de texto fallidas con `max_steps=30`).
- **Estado final:** 12 tareas `completed` y 8 `failed`: las 5 tareas con archivo (endpoint `GET /files/{task_id}` en 404) y 3 tareas de texto tras reintento (vídeo de YouTube, LibreTexts, paper NASA).
- **Techo local:** 12/20 = 60 % si todas las completadas fueran correctas; la puntuación real solo la determina la API al enviar.
- **Consumo:** 4 005 045 tokens de entrada / 118 094 de salida en el estado final; 6 126 480 / 159 626 incluyendo todos los intentos y reintentos (coste de referencia ≈ 1.01 USD según tarifa 0.15/0.60 por Mtok; sujeto al plan Go y a multiplicadores horarios).
- **Mejoras aplicadas para el reintento:** lectura de texto de PDF remotos desde `visit_webpage` y filtrado de resultados de búsqueda que apunten a fuentes de respuestas o contengan el `task_id`.
- **Integridad:** 0 URLs de ground truth/repositorios de soluciones en las evidencias del estado final; el intento previo de la pregunta 2 (URL de dataset de respuestas visible en un resultado de búsqueda, nunca abierta) se descartó y se repitió con el filtro activo.
- **Archivos:** la descarga de los 5 archivos de entrada desde `gaia-benchmark/GAIA` (`2023/validation/<file_name>`) devolvió HTTP 403 por dataset gated; requiere aceptar condiciones. Una vez disponibles en `ATLAS_LOCAL_TASK_FILES_DIR` (solo archivos de entrada, nunca respuestas), esas 5 tareas pueden relanzarse.
- **Exportaciones más recientes:** `exports/results_20261215T002948Z.{json,csv,xlsx}` dentro del directorio del run.
- **Envío oficial:** **no realizado**.

### Ejecuciones descartadas

- `20261214T220915Z-384c6d3f` y `20261214T223303Z-aa7d4625`: descartadas por un bug de inicialización de herramientas (`is_initialized`) y, en la segunda, por evidencias de búsquedas del `task_id`/posibles respuestas antes de implantar el control de integridad. No se envían ni se usan para la puntuación.
- Intento previo de la pregunta 2 dentro del run final: descartado por mostrar en resultados de búsqueda una URL de dataset de respuestas (no abierta); repetido con el filtro de resultados activo.

### Verificación técnica local

- `pytest`: 145 pruebas en verde (unitarias, integración, contrato, herramientas, normalización, seguridad, conectividad, recuperación y prompt injection), con red real bloqueada y sin consumir la API oficial.
- `ruff check` y `mypy`: sin errores.
- `python app.py`: la interfaz arranca en local; sin sesión HF se omite el `LoginButton` OAuth y el envío oficial queda deshabilitado.
- Prueba sintética real de modelo: `"What is 17 * 23? Reply with only the number."` → `391`.

## 9. Integridad académica

Prohibido: incorporar respuestas conocidas, buscar archivos con soluciones del benchmark, consultar repositorios de respuestas GAIA, obtener ground truth de fuentes no autorizadas, manipular puntuaciones, simular ejecuciones, generar resultados ficticios o excluir preguntas. Cualquier incumplimiento invalida la evaluación.

**Control técnico:** el prompt prohíbe buscar ground truth y `atlas.security.integrity` bloquea en `web_search`, `visit_webpage` y `wikipedia_search` las consultas con el `task_id`/UUIDs o frases de respuestas y las URLs de repositorios de soluciones, `expected_answer`, `ground_truth`, `gaia-benchmark/GAIA`, `magentic_dataset` y similares. Las ejecuciones anteriores a la implantación de este control (2026-12-14) se descartan y no se envían.
