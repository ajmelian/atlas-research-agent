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
| 2026-12-15T12:34:17Z | OpenCode Go / `deepseek-v4.1-flash` | **60.0 %** | **12 / 20** | Usuario `ajmelper`; `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main` (Space gratuito `zero-a10g`). Mensaje API: `Score calculated successfully: 12/20 total questions answered correctly (20 valid tasks attempted). High score updated on leaderboard.` Supera el 30 % exigido y alcanza el objetivo del 60 %; no llega a la aspiración del 80 %. |
| 2026-12-15T15:05:59Z | OpenCode Go / `deepseek-v4.1-flash` + `qwen3.8-flash` | **70.0 %** | **14 / 20** | Segundo envío tras recuperar las preguntas 2 (`analyze_video`) y 8 (cabeceras web); se mantuvieron las 16 respuestas anteriores y las preguntas 4 y 15 se enviaron vacías. Mensaje API: `Score calculated successfully: 14/20 total questions answered correctly (20 valid tasks attempted). High score updated on leaderboard.` Supera el mínimo del 30 % y el objetivo del 60 %; no llega a la aspiración del 80 %. |

### Ejecución local real (base del envío oficial)

Informe detallado: [`docs/RESULTS.es.md`](RESULTS.es.md) · [`docs/RESULTS.en.md`](RESULTS.en.md).

- **Fecha:** 2026-12-14 · **Reintentos selectivos:** 2026-12-15 · **Run ID:** `20261214T225316Z-bfac555c`
- **Modelos:** OpenCode Go / `deepseek-v4.1-flash` (principal) y `qwen3.8-flash` (reintentos de texto, visión y vídeo); audio local `faster-whisper:base`.
- **Estado final:** **18 tareas `completed` y 2 `failed`** (techo local 18/20 = 90 %): preguntas 4 (imagen de puzzle de ajedrez) y 15 (paper NASA). Se recuperaron las preguntas 2 (`analyze_video`, respuesta 3), 8 (`Louvrier`, cabeceras de navegador) y 16 (PDF remoto).
- **Archivos:** los 5 archivos de entrada oficiales se descargaron de `gaia-benchmark/GAIA` (`2023/validation/<file_name>`) tras aceptar el propietario las condiciones del dataset gated, solo al buzón local `.atlas/task_files/` (ignorado por Git; sin parquet/metadatos/ground truth). Con `ATLAS_LOCAL_TASK_FILES_DIR` se resolvieron 4 de las 5 tareas con archivo.
- **Audio:** el router de HF devolvió HTTP 402 sin créditos/PRO; se activó el backend local gratuito `faster-whisper:base` (CPU, `int8`). La API sigue disponible como opción.
- **Consumo registrado:** 2 359 757 tokens de entrada / 75 167 de salida en el estado final de las últimas tentativas; 10 525 471 / 252 462 en todos los intentos con datos. Coste de referencia ≈ 1.73 USD según tarifa 0.15/0.60 por Mtok; sujeto al plan Go y a multiplicadores horarios.
- **Integridad:** 0 URLs de ground truth/repositorios de soluciones en las evidencias del estado final.
- **Exportaciones más recientes:** `exports/results_20261215T142700Z.{json,csv,xlsx}` (y exportaciones posteriores) dentro del directorio del run.
- **Envío oficial:** **realizado** con autorización expresa del propietario; primer envío 2026-12-15T12:34:17Z (**60.0 %**, 12/20) y segundo envío 2026-12-15T15:05:59Z (**70.0 %**, 14/20). Las 2 tareas aún fallidas (4 y 15) se enviaron vacías.

### Ejecuciones descartadas

- `20261214T220915Z-384c6d3f` y `20261214T223303Z-aa7d4625`: descartadas por un bug de inicialización de herramientas (`is_initialized`) y, en la segunda, por evidencias de búsquedas del `task_id`/posibles respuestas antes de implantar el control de integridad. No se envían ni se usan para la puntuación.
- Intento previo de la pregunta 2 dentro del run final: descartado por mostrar en resultados de búsqueda una URL de dataset de respuestas (no abierta); repetido con el filtro de resultados activo.

### Verificación técnica local

- `pytest`: 157 pruebas en verde (unitarias, integración, contrato, herramientas, normalización, seguridad, conectividad, recuperación y prompt injection), con red real bloqueada y sin consumir la API oficial.
- `ruff check` y `mypy`: sin errores.
- `python app.py`: la interfaz arranca en local; sin sesión HF se omite el `LoginButton` OAuth y el envío oficial queda deshabilitado.
- Prueba sintética real de modelo: `"What is 17 * 23? Reply with only the number."` → `391`.
- Prueba real de transcripción local: MP3 de tarea transcrito con `faster-whisper:base` en ~2.6 s.

## 9. Integridad académica

Prohibido: incorporar respuestas conocidas, buscar archivos con soluciones del benchmark, consultar repositorios de respuestas GAIA, obtener ground truth de fuentes no autorizadas, manipular puntuaciones, simular ejecuciones, generar resultados ficticios o excluir preguntas. Cualquier incumplimiento invalida la evaluación.

**Control técnico:** el prompt prohíbe buscar ground truth y `atlas.security.integrity` bloquea en `web_search`, `visit_webpage` y `wikipedia_search` las consultas con el `task_id`/UUIDs o frases de respuestas y las URLs de repositorios de soluciones, `expected_answer`, `ground_truth`, `gaia-benchmark/GAIA`, `magentic_dataset` y similares. Las ejecuciones anteriores a la implantación de este control (2026-12-14) se descartan y no se envían.
