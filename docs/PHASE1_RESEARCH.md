# Fase 1 — Investigación, restricciones y propuesta

**Estado:** propuesta documental pendiente de aprobación (puerta D1). No se ha escrito código ejecutable.
**Fecha de verificación:** 2026-12-14.
**Proyecto:** ATLAS Research Agent — Aythami Melián Perdomo, CodeSecure Forge.

## 1. Documentación oficial consultada

| Fuente | Qué se obtuvo |
|---|---|
| https://huggingface.co/learn/agents-course/es/unit4/introduction | Proyecto final: agente propio evaluado con un subconjunto de GAIA; se exige ≥ 30 % para el certificado. |
| https://huggingface.co/learn/agents-course/es/unit4/what-is-gaia | GAIA: 466 preguntas, niveles 1–3, respuestas concisas y Exact Match; GPT-4 con plugins ~15 %, humanos ~92 %. |
| https://huggingface.co/learn/agents-course/en/unit4/hands-on | 20 preguntas de nivel 1 del conjunto de validación; rutas de la API; comparación Exact Match; no incluir `FINAL ANSWER`; `username`, `agent_code` y `answers`; mantener el Space público. |
| https://huggingface.co/spaces/agents-course/Final_Assignment_Template | Plantilla oficial Gradio con `requests` y `pandas`; `BasicAgent` de ejemplo; OAuth (`hf_oauth: true`, 480 min); `SPACE_ID` para construir `agent_code`; botón único que ejecuta y envía. |
| https://agents-course-unit4-scoring.hf.space/docs y `/openapi.json` | Contrato OpenAPI `0.1.0` de la API de evaluación (ver sección 3). |
| https://huggingface.co/docs/smolagents/ | Documentación de `smolagents`; firmas verificadas contra el código fuente de la etiqueta `v1.26.0`. |
| https://huggingface.co/papers/2311.12983 | Artículo GAIA (2023-11-21): razonamiento, multimodalidad, navegación web y uso de herramientas; respuestas no ambiguas. |
| https://huggingface.co/blog/open-deep-research | `CodeAgent` reduce pasos frente a acciones JSON; herramientas de navegador textual e inspector de texto; 55,15 % en validación con el sistema abierto del blog; los retos son contexto, navegador y multimodalidad. |
| https://huggingface.co/docs/hub/spaces-config-reference | YAML del Space: `sdk`, `sdk_version`, `python_version` (por defecto 3.10), `hf_oauth`, `hf_oauth_scopes`, `startup_duration_timeout`. |

## 2. Plantilla oficial inspeccionada

Archivos en la raíz del Space `agents-course/Final_Assignment_Template`: `app.py`, `requirements.txt` (`gradio`, `requests`), `README.md` (YAML con `sdk: gradio`, `sdk_version: 5.25.2`, `app_file: app.py`, `hf_oauth: true`, `hf_oauth_expiration_minutes: 480`) y `.gitattributes`.

Hallazgos relevantes de `app.py`:

- `run_and_submit_all(profile)` obtiene el nombre de usuario de `profile.username`; si no hay perfil, devuelve error.
- Construye `agent_code = f"https://huggingface.co/spaces/{space_id}/tree/main"` a partir de `os.getenv("SPACE_ID")`.
- Descarga `GET /questions`, ejecuta el agente secuencialmente y envía `POST /submit` en la misma función.
- No tiene persistencia, reanudación, separación ejecutar/enviar, límites de pasos, seguridad ni observabilidad: todo eso debe añadirse.
- En local, `SPACE_ID` no existe; el envío debe quedar deshabilitado (no inventar URL ni usuario).

## 3. Contrato real de la API oficial (OpenAPI 0.1.0)

URL base: `https://agents-course-unit4-scoring.hf.space`.

| Ruta | Método | Entrada | Salida / errores |
|---|---|---|---|
| `/questions` | GET | — | Lista de objetos `Question` |
| `/random-question` | GET | — | Un objeto `Question` |
| `/files/{task_id}` | GET | `task_id` en path | Contenido del archivo (`*/*`); 403 acceso denegado; 404 tarea no encontrada, sin archivo o archivo ausente; 500 error del servidor; 422 validación |
| `/submit` | POST | `Submission` | `ScoreResponse`; `ErrorResponse`/`HTTPValidationError` |

Esquemas verificados:

- `Question` (observado en `GET /questions`): `task_id: str` (UUID), `question: str`, `Level: str` (`"1"` en las 20), `file_name: str` (vacío si no hay archivo).
- `AnswerItem`: `task_id: str`, `submitted_answer: str | int | float` (se enviará siempre como `str`).
- `Submission`: `username: str` (minLength 1), `agent_code: str` (minLength 10), `answers: list[AnswerItem]`.
- `ScoreResponse`: `username`, `score: number`, `correct_count: int`, `total_attempted: int`, `message`, `timestamp`.
- `ErrorResponse`: `detail: str`.

Datos observados en `GET /questions` (sin conservar enunciados ni identificadores):

- 20 preguntas, todas de nivel `"1"`.
- 15 sin archivo y 5 con archivo.
- Extensiones de los 5 archivos: `.mp3` (2), `.png` (1), `.py` (1), `.xlsx` (1).
- 2 enunciados contienen URLs o dominios explícitos.

**Discrepancia documentada:** la descripción OpenAPI de `agent_code` dice «The Python class code for the agent», pero la plantilla oficial y el enunciado del proyecto usan la URL pública del Space. Se sigue la plantilla y el enunciado (`https://huggingface.co/spaces/{SPACE_ID}/tree/main`).

**Defecto externo detectado (bloqueante potencial):** el 2026-12-14, `GET /files/{task_id}` devolvió HTTP 404 con `{"detail":"No file path associated with task_id ..."}` para las 5 tareas que declaran `file_name`, y también 404 para una tarea sin archivo. El endpoint existe y está documentado, pero la asociación de archivos no está operativa en ese momento. Implicaciones:

- El cliente debe devolver error tipado no reintentable y la evaluación debe continuar con el resto de preguntas.
- Las 5 tareas con archivo quedan en riesgo de no poder resolverse si el defecto persiste.
- No se usará el dataset GAIA con respuestas ni repositorios de soluciones para sortearlo (integridad académica).
- Antes de la evaluación oficial hay que reintentar el endpoint y, si persiste, decidir con el propietario del proyecto.

## 4. Versiones estables verificadas (PyPI, 2026-12-14)

| Paquete | Última estable | Python requerido | Notas |
|---|---|---|---|
| `smolagents` | 1.26.0 | ≥ 3.10 | `InferenceClientModel`, `OpenAIModel`, `LiteLLMModel`, `CodeAgent`, `ToolCallingAgent`, `LocalPythonExecutor` |
| `gradio` | 6.33.0 (última 5.x: 5.50.0) | ≥ 3.10 | La plantilla usa 5.25.2; `smolagents[gradio]` exige ≥ 5.14.0 |
| `httpx` | 0.29.0 | ≥ 3.10 | Cliente HTTP |
| `beautifulsoup4` | 4.15.0 | ≥ 3.7 | Extracción de texto HTML |
| `pandas` | 3.1.2 | ≥ 3.11 | Hojas tabulares |
| `openpyxl` | 3.1.5 | ≥ 3.8 | XLSX (XLS legacy requiere `xlrd`) |
| `pymupdf` | 2.2 | ≥ 3.11 | PDF |
| `pillow` | 13.0.0 | ≥ 3.11 | Imágenes |
| `litellm` | 1.113.4 | ≥ 3.10 | Opcional |
| `ddgs` | 9.16.1 | ≥ 3.10 | Búsqueda DuckDuckGo sin clave (no oficial) |
| `wikipedia-api` | 0.17.0 | ≥ 3.11 | Alternativa; se puede usar la API MediaWiki directamente con `httpx` |
| `pytest` / `ruff` / `mypy` | 9.2.0 / 0.17.7 / 2.4.1 | ≥ 3.7 / 3.10 | Calidad |
| `huggingface-hub` | 2.7.0 | ≥ 3.10 | Requisito de `smolagents` |
| `opentelemetry-api` | 1.46.1 | ≥ 3.10 | Opcional |

Entorno local observado: Python 3.14.4, `uv`, `git`, `openspec` 1.13.0 (OpenSpec CLI; última publicada en npm 2.4.1), sin paquetes del proyecto instalados todavía. El proyecto fijará Python 3.12+ (compatible con el código y con Spaces). En el Space la versión se declara con `python_version` en el YAML.

### Firmas de `smolagents` 1.26.0 verificadas en código fuente

- `InferenceClientModel(model_id="Qwen/Qwen3-Next-80B-A3B-Thinking", provider=None, token=None, timeout=120, client_kwargs=None, custom_role_conversions=None, api_key=None, bill_to=None, base_url=None, **kwargs)`.
- `OpenAIModel(model_id, api_base=None, api_key=None, organization=None, project=None, client_kwargs=None, custom_role_conversions=None, flatten_messages_as_text=False, **kwargs)`.
- `LiteLLMModel(model_id=None, api_base=None, api_key=None, custom_role_conversions=None, flatten_messages_as_text=None, **kwargs)`.
- `CodeAgent(tools, model, prompt_templates=None, additional_authorized_imports=None, planning_interval=None, executor=None, executor_type="local"|"blaxel"|"e2b"|"modal"|"docker", executor_kwargs=None, max_print_outputs_length=None, stream_outputs=False, use_structured_outputs_internally=False, code_block_tags=None, **kwargs)`; los `kwargs` del agente base incluyen `instructions`, `max_steps=20`, `step_callbacks`, `final_answer_checks`, `return_full_result`.
- `ToolCallingAgent(tools, model, prompt_templates=None, planning_interval=None, stream_outputs=False, max_tool_threads=None, **kwargs)`.
- `Agent.run(task, stream=False, reset=True, images=None, additional_args=None, max_steps=None, return_full_result=None)`; con `return_full_result=True` devuelve `RunResult(output, token_usage, steps, timing, state)`.
- `LocalPythonExecutor`: `MAX_OPERATIONS = 10_000_000`, `DEFAULT_MAX_LEN_OUTPUT = 50_000`; documentación oficial advierte de que no es un sandbox completo.

## 5. Modelos y proveedores disponibles

- `GET https://router.huggingface.co/v1/models` (público) devolvió 104 modelos con proveedores, contexto, modalidades, soporte de herramientas, precios y estado.
- Ningún proveedor de esos modelos estaba marcado `is_free` en la verificación. Los modelos con `supports_tools: true` tienen precios por token (por ejemplo, el orden de magnitud más bajo observado ronda 0,03–0,15 USD por millón de tokens de entrada o salida según modelo/proveedor; los precios cambian).
- El plan gratuito de Hugging Face Inference Providers depende de la cuenta, de los créditos incluidos y de la disponibilidad del proveedor; no se puede garantizar coste cero ni disponibilidad sin token.
- **No hay `HF_TOKEN`, `OPENAI_API_KEY` ni claves de proveedor en el entorno local de esta fase.** Por tanto, la llamada real a un modelo y la verificación de tool calling quedan **NO VERIFICADAS** hasta que el operador configure el secreto.
- La arquitectura es agnóstica: `ATLAS_MODEL_PROVIDER` (`hf` | `openai_compatible` | `litellm`), `ATLAS_MODEL_ID`, endpoint y credenciales por entorno. El modelo multimodal y el transcriptor de audio se configuran aparte.

## 6. Restricciones técnicas

1. **Hardware:** CPU gratuito de Hugging Face Spaces; sin GPU. Los modelos multimodales y de audio se usan por API configurable o modelos locales ligeros; no se ejecutan modelos grandes en el Space.
2. **Tiempo:** una evaluación de 20 preguntas con un agente de varios pasos puede durar decenas de minutos; el Space debe usar cola, progreso incremental, persistencia y reanudación. La evaluación oficial no debe lanzarse desde una función que pueda cortarse sin checkpoint.
3. **Secretos:** solo en Hugging Face Secrets / variables de entorno; nunca en la interfaz, el repositorio, los logs ni el ejecutor de código.
4. **Exact Match:** la API compara de forma exacta; la respuesta debe ser solo la respuesta solicitada, sin `FINAL ANSWER`, Markdown, explicaciones ni normalizaciones agresivas.
5. **Integridad:** nada de respuestas codificadas, ground truth, repositorios de soluciones, simulación ni exclusión de preguntas.
6. **Despliegue:** un Space Gradio no ofrece Docker-in-Docker; el ejecutor por defecto es `LocalPythonExecutor` restringido y la opción Docker queda para local o entornos que lo soporten.
7. **Archivos:** 5 de 20 tareas tienen archivo; `.py` debe tratarse como texto inerte, nunca ejecutarse. El endpoint de descarga está devolviendo 404 actualmente.
8. **Coste:** no se contrata ni habilita infraestructura de pago sin autorización expresa. El operador debe autorizar el gasto en el proveedor del modelo antes de la evaluación oficial.

## 7. Arquitectura mínima funcional propuesta

Monolito modular de un proceso:

- **Gradio (`app.py`)**: autenticación HF, configuración no sensible, pregunta personalizada, pregunta aleatoria, evaluación con progreso, tabla, exportación, envío independiente y puntuación oficial.
- **Agente (`atlas.agent`)**: `CodeAgent` de `smolagents` con prompt evaluado, herramientas ligadas a la tarea, recuperación acotada y captura de `RunResult`.
- **Adaptador de modelos (`atlas.models`)**: `InferenceClientModel` / `OpenAIModel` / `LiteLLMModel` según entorno.
- **Herramientas (`atlas.tools`, `atlas.research.web`, `atlas.multimodal`, `atlas.files`)**: las 11 herramientas obligatorias con límites y errores estructurados.
- **Cliente GAIA (`atlas.gaia`)**: `httpx`, modelos tipados, reintentos acotados, streaming con límite de tamaño.
- **Validación (`atlas.validation`)**: restricciones de formato, higiene de respuesta, Exact Match y evidencias separadas.
- **Evaluación (`atlas.evaluation`)**: 20 preguntas, checkpoint atómico, reanudación, intentos, exportación JSON/CSV/XLSX y envío separado.
- **Seguridad (`atlas.security`)**: anti-SSRF, confinamiento de rutas, ZIP seguro, redacción, ejecutor restringido.
- **Observabilidad (`atlas.observability`)**: logs JSON, trazas JSONL, tokens/costes, OpenTelemetry opcional.

Detalle completo en `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/EVALUATION.md` y `docs/DEPLOYMENT.md`, y en `openspec/changes/build-atlas-research-agent/design.md`.

## 8. Riesgos, dependencias y costes

| Riesgo | Impacto | Mitigación |
|---|---|---|
| `GET /files/{task_id}` devuelve 404 | 5 tareas con archivo no resolubles | Error tipado, reintento manual antes de evaluar, decisión del operador; no usar ground truth |
| Sin token de modelo en el entorno | No se puede verificar ni ejecutar el agente real | El operador configura el secreto; la suite usa dobles; la UI muestra configuración incompleta |
| Modelo sin tool calling fiable | Respuestas incorrectas o límite de pasos | Verificar modelo antes de la evaluación; opción `ToolCallingAgent`; presupuesto de pasos |
| Coste de inferencia | Gasto no autorizado | Modelo económico, límites de tokens, concurrencia 1, estimación visible, autorización previa |
| `LocalPythonExecutor` no es sandbox | Escapada de código generado | Importaciones mínimas, sin secretos en entorno, límites, opción Docker, riesgo residual documentado |
| Prompt injection en web/archivos | Alteración de instrucciones o fuga de datos | Delimitación como dato no confiable, pruebas sintéticas, herramientas sin secretos |
| Rate limits | Fallos transitorios | Backoff con jitter, reintentos acotados, `requests_per_minute`, concurrencia 1 |
| Alucinación | Exact Match fallido | Instrucciones anti-fabricación, verificación de fuentes, validador de formato |
| Gradio 6 vs 5.50 / OAuth | Fallo de interfaz en el Space | Fijar versión compatible y probar OAuth en el Space antes de la evaluación |
| Conexión larga del Space | Ejecución cortada | Checkpoint por tarea, reanudación, exportación previa al envío |

**Estimación de coste (orientativa, no verificada):** una evaluación de 20 preguntas con 8–12 pasos por pregunta y contexto creciente puede consumir del orden de 0,5–3 millones de tokens de entrada y 50 000–300 000 de salida, dependiendo del modelo y de los reintentos. Con precios de referencia de 0,10–1,00 USD por millón de tokens, el coste podría situarse entre menos de 1 USD y varios USD por evaluación completa. Es solo una horquilla de planificación; el coste real se mostrará en la interfaz cuando el proveedor informe de tokens y el operador configure precios.

## 9. Artefactos generados en esta fase

- `openspec/` inicializado con OpenSpec CLI (schema `spec-driven`, `openspec/config.yaml`).
- `openspec/changes/build-atlas-research-agent/proposal.md`
- `openspec/changes/build-atlas-research-agent/design.md`
- `openspec/changes/build-atlas-research-agent/tasks.md`
- `openspec/changes/build-atlas-research-agent/specs/{agent-core,research-tools,gaia-api-client,answer-validation,evaluation-persistence,gradio-interface,security-controls,observability,deployment}/spec.md`
- `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/EVALUATION.md`, `docs/DEPLOYMENT.md`, `docs/PHASE1_RESEARCH.md`
- `README.md`, `CHANGELOG.md`, `LICENSE`

Validación OpenSpec: `openspec validate build-atlas-research-agent --strict` → válido.

## 10. Decisiones aprobadas por el propietario (2026-12-14)

1. **Aprobadas** las especificaciones y el plan de tareas; se pasa a implementación TDD.
2. **Modelo/proveedor:** OpenCode Go con DeepSeek V4.1 Flash (`deepseek-v4.1-flash`, actualización 1214) mediante API compatible con OpenAI en `https://opencode.ai/inference/go/openai/v1`. Verificado en `GET https://opencode.ai/inference/go/v1/models` (público): 37 modelos; `deepseek-v4.1-flash` soporta herramientas, razonamiento, salida estructurada y entrada de imagen (jpeg/png/gif/webp); contexto 1 000 000, salida hasta 384 000; precio publicado 0,15 USD/Mtok de entrada y 0,60 USD/Mtok de salida, con multiplicador 2× en franjas horarias concretas (laborables UTC 01:00–04:00 y 06:00–10:00). La documentación de Go indica cabeceras `x-opencode-session` estable por conversación y `User-Agent` propio; la clave es una API key de OpenCode Console (`oc_sk_...`) guardada como secreto. El modelo también sirve para análisis de imagen por sus modalidades.
3. **Audio:** backend por API. Propuesta aceptada de diseño: cliente OpenAI-compatible `POST /audio/transcriptions` con el router de Hugging Face Inference Providers como valor por defecto (`https://router.huggingface.co/v1`, `openai/whisper-large-v3-turbo`, token `HF_TOKEN`), configurable a cualquier proveedor compatible.
4. **Archivos 404:** se investiga el código público del Space de puntuación y se proponen medidas en la sección 11.

## 11. Propuestas para subsanar el 404 de `GET /files/{task_id}`

**Evidencia del código público `agents-course/Unit4_scoring/main.py`:** `load_questions()` carga `gaia-benchmark/GAIA` y solo rellena `task_file_paths[task_id]` si `item["file_path"]` es una ruta existente en el contenedor (`os.path.exists(local_file_path)`). El endpoint `/files/{task_id}` consulta ese diccionario y devuelve 404 si el `task_id` no está. El Dockerfile define `HF_HOME=/app/.cache/huggingface` y `ALLOWED_CACHE_BASE=/app/.cache`. La causa más probable del fallo es que `file_path` del dataset no sea una ruta absoluta existente en el contenedor o que el archivo no esté descargado en la caché de datasets. No se ha accedido al dataset ni a ground truth para confirmarlo.

Propuestas, por orden de preferencia:

1. **Reportar a mantenedores** del curso con esta evidencia y pedir que resuelvan `file_path` contra la caché o descarguen el archivo con `hf_hub_download`. El código ya importa `hf_hub_download` pero no lo usa para el mapeo.
2. **Reintento diferido:** el cliente no reintenta el 404, pero la UI permite reintentar la tarea más tarde; si el endpoint se corrige, la reanudación la resolverá sin repetir el resto.
3. **Buzón local opcional (`ATLAS_LOCAL_TASK_FILES_DIR`):** implementado en `DownloadTaskFileTool`; si la API devuelve 404 y existe `<task_id>__<file_name>` o `<task_id>/<file_name>` en el directorio configurado, la herramienta copia el archivo de entrada al workspace y marca `source: local_inbox`. Deshabilitado por defecto; solo con archivos de entrada de procedencia legítima. Nunca ground truth. Re-verificado el 2026-12-14 tras la implementación: el endpoint sigue devolviendo 404 en las 5 tareas.
4. **Subida manual por tarea en la interfaz:** posible extensión posterior; no necesaria para el MVP si existe el buzón local.
5. **Dataset oficial gated (comprobado 2026-12-15):** los archivos de entrada están en `gaia-benchmark/GAIA` → `2023/validation/<file_name>`, pero el repositorio es `gated` y la descarga devuelve HTTP 403 hasta que la cuenta acepta las condiciones en https://huggingface.co/datasets/gaia-benchmark/GAIA. Solo se descargarían los 5 archivos de entrada (nunca parquet, metadatos ni ground truth) al buzón local.
6. **Descartado:** consultar el dataset GAIA con respuestas, repositorios de soluciones o crear un fork del Space de puntuación como si fuera la API oficial.

Con 15 tareas sin archivo, si las 5 con archivo fallaran, el techo teórico sería 15/20 = 75 %; el mínimo de 6/20 = 30 % sigue siendo alcanzable con las tareas de texto. No se garantiza puntuación.
