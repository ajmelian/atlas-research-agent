## Context

Ver `proposal.md` para la motivación y `docs/PHASE1_RESEARCH.md` para la evidencia de la investigación previa. El repositorio está vacío. La implementación debe caber en un único proceso Gradio sobre hardware CPU gratuito de Hugging Face Spaces, sin bases de datos externas ni microservicios, usando `smolagents==1.26.0` (última versión estable verificada en PyPI el 2026-12-14) y Python 3.12+.

Restricciones verificadas que condicionan el diseño:

- La API oficial (`https://agents-course-unit4-scoring.hf.space`, OpenAPI `0.1.0`) expone `GET /questions`, `GET /random-question`, `GET /files/{task_id}` y `POST /submit`.
- `GET /questions` devuelve una lista de 20 objetos con campos `task_id`, `question`, `Level` y `file_name`; 5 tareas tienen archivo (`.mp3` ×2, `.png`, `.py`, `.xlsx`) y 15 no.
- En la verificación del 2026-12-14, `GET /files/{task_id}` devolvió HTTP 404 (`No file path associated with task_id ...`) para las 5 tareas con archivo. Es un defecto externo potencialmente temporal; el cliente debe tratarlo como error tipado no reintentable y la evaluación debe continuar.
- El esquema `Submission` describe `agent_code` como «The Python class code for the agent», pero la plantilla oficial y las instrucciones del proyecto usan la URL pública del Space (`https://huggingface.co/spaces/{SPACE_ID}/tree/main`). Se sigue la plantilla y el enunciado del proyecto.
- No hay `HF_TOKEN` ni credenciales de proveedor en el entorno local de desarrollo; la disponibilidad real de modelos y el soporte de tool calling deben verificarse con el token del operador antes de la evaluación oficial.
- El router de Hugging Face devolvió 104 modelos públicos; ninguno estaba marcado `is_free` en el momento de la verificación y los modelos con soporte de herramientas tienen precios por token. El plan gratuito de Inference Providers depende de la cuenta y de créditos limitados; no se garantiza coste cero.
- `smolagents` 1.26.0 expone `InferenceClientModel`, `OpenAIModel`, `LiteLLMModel`, `CodeAgent`, `ToolCallingAgent` y `LocalPythonExecutor`. `RunResult` incluye `output`, `token_usage`, `steps`, `timing` y `state`.

## Goals / Non-Goals

**Goals:**

- Un monolito modular en Python con separación clara entre configuración, adaptador de modelo, agente, herramientas, cliente GAIA, validación, evaluación/persistencia, seguridad y observabilidad.
- Comportamiento reproducible y testeable sin consumir la API oficial ni proveedores externos durante las pruebas.
- Reanudación fiable de evaluaciones interrumpidas y separación estricta entre ejecutar, exportar y enviar.
- Controles de seguridad proporcionados al riesgo de un agente que navega, descarga archivos y ejecuta código generado por un LLM.

**Non-Goals:**

- No se implementan microservicios, bases de datos externas, colas distribuidas ni autenticación propia.
- No se entrena ni se ajusta ningún modelo.
- No se usa el dataset GAIA con respuestas ni repositorios de soluciones.
- No se garantiza una puntuación concreta; solo se garantiza que la evaluación sea real, completa y trazable.
- No se integra E2B, Modal ni otros sandboxes de pago sin autorización expresa.

## Decisions

### D1. Monolito modular Gradio + paquete `atlas`

**Decisión:** Un único proceso con `app.py` como entrada Gradio y el paquete `src/atlas/` con módulos cohesivos:

```text
app.py
src/atlas/
├── agent.py            # construcción del agente smolagents por tarea
├── config.py           # configuración tipada desde entorno
├── models.py           # adaptador de modelos (HF / OpenAI-compatible / LiteLLM)
├── prompts.py          # instrucciones del agente y plantillas de evaluación
├── validation.py       # validador de formato y limpieza final
├── files.py            # gestor de archivos confinado por tarea
├── research/web.py     # búsqueda web, visita de páginas, Wikipedia
├── multimodal.py       # análisis de imagen y transcripción de audio
├── gaia/
│   ├── client.py       # cliente HTTP de la API oficial
│   ├── schemas.py      # modelos tipados de pregunta, envío y puntuación
│   └── errors.py       # errores tipados de API
├── tools/              # herramientas @tool/Tool (una por capacidad)
├── evaluation/
│   ├── runner.py       # evaluación de 20 preguntas, reanudación
│   ├── store.py        # persistencia local atómica
│   └── export.py       # exportación JSON/CSV/XLSX
├── security/
│   ├── url_guard.py    # validación anti-SSRF
│   ├── path_guard.py   # confinamiento de rutas y ZIP
│   ├── redaction.py    # redacción de secretos
│   └── executor.py     # fábrica de ejecutores restringidos
└── observability/
    ├── logging.py      # logs JSON y trazas
    ├── tracing.py      # trazas por ejecución
    ├── usage.py        # tokens y costes
    └── telemetry.py    # OpenTelemetry opcional
```

**Alternativas:** separar frontend/backend o usar una base de datos. Se descartan por complejidad operativa y porque el volumen es de 20 preguntas por ejecución. La persistencia en archivos JSON atómicos es suficiente y sobrevive a reinicios dentro del disco del Space.

### D2. Adaptador de modelos agnóstico al proveedor

**Decisión:** `config.py` define `ATLAS_MODEL_PROVIDER` con valores `hf` (por defecto), `openai_compatible` y `litellm`. `models.py` construye:

- `hf`: `InferenceClientModel(model_id=..., provider=..., token=..., timeout=..., requests_per_minute=..., temperature=..., max_tokens=...)`.
- `openai_compatible`: `OpenAIModel(model_id=..., api_base=..., api_key=..., timeout/requests_per_minute vía kwargs, temperature=..., max_tokens=...)`.
- `litellm`: `LiteLLMModel(model_id=..., api_base=..., api_key=..., temperature=..., max_tokens=...)` solo si el extra está instalado.

Las claves se resuelven desde `ATLAS_API_KEY`, con respaldo en `HF_TOKEN` u `OPENAI_API_KEY` según proveedor. El modo multimodal (`ATLAS_VISION_PROVIDER`/`ATLAS_VISION_MODEL`) y el transcriptor (`ATLAS_AUDIO_BACKEND`) se configuran por separado para no obligar a que el modelo de razonamiento sea multimodal.

**Decisión aprobada (2026-12-14):** el modelo por defecto es **OpenCode Go / DeepSeek V4.1 Flash** mediante el proveedor `openai_compatible`:

- `ATLAS_API_BASE=https://opencode.ai/inference/go/openai/v1`
- `ATLAS_MODEL_ID=deepseek-v4.1-flash`
- `ATLAS_API_KEY=oc_sk_...` (clave personal o de service account de OpenCode Console, guardada como secreto)
- Cabeceras `User-Agent: atlas-research-agent/0.1` y `x-opencode-session: <id estable por tarea>` enviadas con `client_kwargs={"default_headers": ...}` de `OpenAIModel`.
- Precio de referencia publicado por el endpoint de modelos de Go: 0,15 USD/millón de tokens de entrada y 0,60 USD/millón de salida (sujeto a multiplicador 2× en franjas horarias y a los límites mensuales del plan Go). Se configura por entorno; no se asume coste cero.
- El mismo modelo declara modalidades de entrada de imagen (`image/jpeg`, `image/png`, `image/gif`, `image/webp`), por lo que el analizador de imágenes lo reutiliza por defecto y permite sobrescribir modelo/base/clave con `ATLAS_VISION_*`.

**Audio (decisión aprobada, actualizada 2026-12-15):** el router de Hugging Face devolvió HTTP 402 sin créditos pre-pagados/PRO, por lo que el backend por defecto pasa a ser local y gratuito: `faster-whisper` en CPU (`ATLAS_AUDIO_BACKEND=local`, modelo `base`, `int8`, decodificación con ffmpeg/`imageio-ffmpeg`). Se mantiene como opción configurable el backend por API compatible con OpenAI `POST /audio/transcriptions`. Texto original: backend por API compatible con OpenAI `POST /audio/transcriptions`. Por defecto se usa el router de Hugging Face Inference Providers (`ATLAS_AUDIO_API_BASE=https://router.huggingface.co/v1`, `ATLAS_AUDIO_MODEL=openai/whisper-large-v3-turbo`, clave `ATLAS_AUDIO_API_KEY` con respaldo en `HF_TOKEN`). Es configurable para cualquier endpoint compatible (por ejemplo, otro proveedor con Whisper) cambiando base, modelo y clave.

**Alternativas:** acoplarse a un único SDK o a un endpoint fijo. Se descarta porque el enunciado exige independencia de proveedor y porque la disponibilidad de modelos gratuitos cambia.

### D2.1. Propuestas para el 404 de `GET /files/{task_id}`

El código público del Space de puntuación (`agents-course/Unit4_scoring`, `main.py`) muestra que `load_questions()` carga `gaia-benchmark/GAIA` y solo guarda `task_file_paths[task_id]` si `item["file_path"]` existe como archivo en el sistema de archivos del contenedor (`os.path.exists(local_file_path)`). El endpoint devuelve 404 si el `task_id` no está en ese diccionario. La causa más probable es que `file_path` del dataset no sea una ruta absoluta existente en el contenedor o que el archivo no se haya descargado a `/app/.cache`. No se ha accedido a ground truth ni al dataset para confirmarlo.

Propuestas, por orden de preferencia:

1. **Reportar el defecto a los mantenedores del curso** (foro/Discord de Hugging Face) con la evidencia: 5 tareas con `file_name`, todas con 404 `No file path associated with task_id`, y la hipótesis basada en `main.py`. No requiere cambios en nuestro código.
2. **Reintento diferido y trazado:** el cliente no reintenta el 404 (no es transitorio a corto plazo), pero la interfaz permite reintentar la descarga de la tarea más tarde; si el endpoint se corrige, la reanudación la resolverá.
3. **Buzón local opcional y explícito (`ATLAS_LOCAL_TASK_FILES_DIR`):** si la API responde 404 y el operador ha depositado legítimamente el archivo de entrada de la tarea (con nombre `<task_id>__<file_name>` o `<task_id>/<file_name>`), la herramienta lo copia al workspace de la tarea. El archivo debe proceder de una fuente autorizada de datos de entrada, nunca de ground truth ni de repositorios de respuestas; la procedencia se registra en la evidencia. Deshabilitado por defecto.
4. **Subida manual en la interfaz (opcional, fase posterior):** permitir adjuntar el archivo de entrada de una tarea concreta antes de ejecutarla. Queda fuera del MVP para no ampliar la superficie de la UI; el buzón local cubre el caso de uso en CPU/Space.
5. **No usar el dataset GAIA con respuestas ni forks del Space de puntuación:** se descarta por integridad académica y porque un fork no sería la API oficial.

Con 15 tareas sin archivo, el techo teórico si las 5 fallaran sería del 75 %; el mínimo del 30 % sigue siendo alcanzable con 6 aciertos entre las 15 restantes. No se garantiza ninguna cifra.

### D3. Agente: `CodeAgent` principal, `ToolCallingAgent` opcional

**Decisión:** Se usa `CodeAgent` de `smolagents` con `instructions` del prompt del agente evaluado, `tools` construidas por tarea, `max_steps` configurable (por defecto 20), `planning_interval` configurable, `additional_authorized_imports` mínimo (`math`, `statistics`, `re`, `json`, `datetime`, `collections`, `itertools`, `unicodedata`) y `executor_type` configurable (`local` por defecto, `docker` si el entorno lo soporta). `return_full_result=True` para obtener `RunResult`. Un modo `ATLAS_AGENT_TYPE=tool_calling` permite usar `ToolCallingAgent` cuando el modelo no genere código fiable.

Cada pregunta se ejecuta con una instancia de agente y un `TaskContext` (task_id, question, file_name, workspace). Las herramientas sensibles (descarga de archivo, lectura/escritura) reciben el contexto en su constructor, de modo que no dependen de que el LLM respete el `task_id`. Los pasos se capturan con `step_callbacks` para registrar herramientas usadas, errores y duraciones sin depender de parsear logs.

**Alternativas:** una secuencia fija de herramientas o un pipeline determinista. Se descarta porque el enunciado exige selección dinámica y porque GAIA mezcla preguntas de razonamiento, web, archivos y multimodalidad.

### D4. ¿Frontera de seguridad del ejecutor?

**Decisión:** `LocalPythonExecutor` de `smolagents` es la opción por defecto en CPU gratuito, con importaciones mínimas, límite de operaciones (10 000 000 por defecto, configurable a la baja si la versión lo permite), `max_print_outputs_length` acotado y sin secretos en el entorno del proceso hijo/ejecutor. Se documenta explícitamente que la lista de importaciones no es una frontera de seguridad completa (la documentación de `smolagents` lo advierte). La herramienta `PythonCalculator` reutiliza el ejecutor restringido y no expone `eval`/`exec` nativos. Si `ATLAS_EXECUTOR_TYPE=docker` está configurado y Docker está disponible, se usa `DockerExecutor` con red deshabilitada y límites de recursos; si no puede inicializarse, se falla explícitamente. No se habilitan ejecutores remotos de pago (E2B, Modal, Blaxel) sin autorización.

**Trade-off:** en un Space Gradio no hay acceso al daemon de Docker, por lo que el modo por defecto es `local` con defensa en profundidad (herramientas sin secretos, sin acceso a red desde el ejecutor, límites de pasos/tiempo, redacción). Es un riesgo residual aceptado y documentado en `docs/SECURITY.md`.

### D5. Herramientas como clases `Tool` con contexto de tarea

**Decisión:** Cada herramienta obligatoria es una clase derivada de `smolagents.Tool` (o función `@tool` cuando no necesita estado) con `name`, `description`, `inputs`, `output_type` y `forward`. La documentación de cada herramienta indica al LLM que las salidas externas son datos no confiables. Las herramientas devuelven texto/JSON estructurado, nunca excepciones sin capturar; los errores se convierten en observaciones interpretables. Límites por defecto (configurables):

| Herramienta | Límites clave |
|---|---|
| Web Search | 5 resultados, timeout 15 s, proveedor `ddgs` por defecto |
| Visit Webpage | 2 MB, timeout 15 s, 5 redirecciones, 20 000 caracteres de texto |
| Wikipedia Search | 5 resultados, API pública, idioma configurable |
| Download Task File | 20 MB, solo `task_id` actual, 2 reintentos transitorios |
| PDF Reader | 50 páginas, 100 000 caracteres, 20 MB |
| Spreadsheet Reader | 50 000 filas, 200 columnas, operaciones declarativas |
| Python Calculator | 10⁶–10⁷ operaciones, 5 s, 20 000 caracteres de salida |
| Image Analyzer | 10 MB, 4096×4096 px, modelo multimodal configurable |
| Audio Transcriber | 25 MB, 10 min, backend configurable |
| Archive Reader | 100 entradas, 50 MB descomprimido, ratio 100:1 |
| Answer Validator | determinista, sin efectos laterales |

**Alternativas:** usar herramientas integradas de `smolagents` (`WebSearchTool`, etc.). Se descartan como únicas porque no cubren descarga de tareas, hojas de cálculo, ZIP, audio ni control de límites exigido; se pueden usar como inspiración.

### D6. Cliente GAIA tipado y errores

**Decisión:** `gaia/client.py` usa `httpx.Client` con `base_url`, timeouts separados de conexión/lectura, transporte inyectable para pruebas y reintentos acotados con backoff exponencial y jitter para 429/5xx/timeouts. Los errores 403/404/422 no se reintentan. La descarga de archivos se hace en streaming con corte al superar `ATLAS_MAX_DOWNLOAD_MB`. Los modelos `Question`, `AnswerItem`, `SubmissionRequest` y `ScoreResponse` se definen con `dataclasses`/Pydantic (se prefiere Pydantic si se instala como dependencia de `gradio`/`smolagents`; en su defecto, dataclasses validadas) y se validan al recibir. El cliente no conoce respuestas ni identificadores de tareas.

### D7. Validación de respuesta y Exact Match

**Decisión:** `validation.py` implementa:

1. **Limpieza mínima:** `strip()` y colapso de espacios/saltos exteriores; nunca minúsculas, eliminación de puntuación, conversión de números o unidades.
2. **Detección de restricciones:** analiza el enunciado (en inglés) para señalar restricciones explícitas: lista separada por comas, orden, singular/plural, número de decimales, unidades, formato de sí/no, etc. Las reglas son heurísticas conservadoras: si no hay certeza, no se impone restricción y se registra como no verificada.
3. **Higiene:** rechaza `FINAL ANSWER`, Markdown, explicaciones, multilínea no solicitada y respuestas vacías.
4. **Registro de evidencias:** las fuentes, URLs, herramientas y ajustes se guardan en `evidence` separado de `answer`.

La validación se ofrece como herramienta al agente y como control final determinista. Si el control final falla, se permite un único intento de recuperación acotado.

**Alternativas:** normalizar agresivamente para «mejorar» la coincidencia. Se descarta porque la API usa Exact Match y normalizar de más puede convertir respuestas válidas en incorrectas.

### D8. Evaluación, persistencia y reanudación

**Decisión:** Directorio de ejecuciones configurable (`ATLAS_RUN_DIR`, por defecto `.atlas/runs`). Estructura:

```text
<run_dir>/<run_id>/
├── run.json              # metadatos de ejecución, estado global, configuración no sensible
├── tasks/<task_id>.json  # estado, respuesta, evidencias, métricas por tarea
├── traces/<task_id>.jsonl
└── exports/              # JSON/CSV/XLSX generados
```

Cada escritura usa archivo temporal en el mismo directorio + `os.replace`. Estados de tarea: `pending`, `running`, `completed`, `failed`, `cancelled`. Al reanudar, `running` se trata como `pending`. `force=True` permite reevaluar tareas concretas o todas conservando el historial anterior en `attempts`. La concurrencia por defecto es 1. El envío oficial lee la última respuesta terminal de cada una de las 20 tareas y no modifica la ejecución.

**Alternativas:** SQLite embebido. Es viable, pero añade esquema/migraciones para un volumen mínimo; JSON atómico por tarea es más simple y reanudable. Si más adelante se necesita consulta concurrente, se puede migrar sin cambiar el contrato.

### D9. Interfaz Gradio y ejecución en CPU gratuito

**Decisión:** `gr.Blocks` con `gr.LoginButton`, estado de sesión OAuth, panel de configuración no sensible, pestañas o secciones para pregunta personalizada, pregunta aleatoria, evaluación completa, tabla de resultados/exportación y envío oficial. Las ejecuciones largas usan funciones generadoras que hacen `yield` tras cada pregunta para actualizar progreso y tabla. `demo.queue(default_concurrency_limit=1)`. `app.py` detecta `SPACE_ID` y lo pasa al constructor de la URL de código; si falta, deshabilita el envío. En local se usa `.env` (no versionado) o variables de entorno. El README del Space declara `sdk: gradio`, `python_version: "3.12"`, `hf_oauth: true`, `hf_oauth_expiration_minutes: 480` y hardware CPU por defecto.

### D10. Observabilidad y costes

**Decisión:** Logs JSON a stdout y trazas JSONL por tarea. `usage.py` toma `RunResult.token_usage` cuando está disponible; los precios se configuran opcionalmente con `ATLAS_PRICE_INPUT_PER_MTOK` y `ATLAS_PRICE_OUTPUT_PER_MTOK` (USD por millón de tokens) y el coste se calcula con la fórmula del requisito REQ-OBS-02; sin precios o sin tokens se muestra `no disponible`. OpenTelemetry es opcional, desactivado por defecto (`ATLAS_OTEL_ENABLED=false`).

## Risks / Trade-offs

- **[Files endpoint devuelve 404 para las 5 tareas con archivo]** → El cliente devuelve error tipado; la UI lo muestra; se registra como bloqueo externo. Antes de la evaluación oficial debe comprobarse de nuevo el endpoint. Mitigación posible solo si el operador decide una fuente alternativa lícita; no se usa ground truth.
- **[Sin credenciales de modelo en el entorno de desarrollo]** → La suite usa dobles; la verificación real de modelo/proveedor se hace con el secreto del operador antes de enviar. La UI muestra configuración incompleta si falta.
- **[Modelos gratuitos limitados o inexistentes]** → El coste real de una evaluación de 20 preguntas puede ser de céntimos a pocos dólares según modelo; se documenta una estimación y se exige autorización antes de usar un proveedor de pago. Se recomienda configurar un modelo económico con tool calling y límites de tokens.
- **[`LocalPythonExecutor` no es sandbox completo]** → Importaciones mínimas, sin secretos en el entorno, sin herramientas de red desde el ejecutor, límites de operaciones/tiempo/salida, y opción Docker. Riesgo residual documentado.
- **[Prompt injection en páginas/archivos]** → Contenido delimitado y etiquetado como no confiable, instrucciones del sistema explícitas, pruebas sintéticas de inyección, herramientas sin acceso a secretos.
- **[Modelo sin visión o sin audio]** → La herramienta devuelve error explícito; no se inventa contenido. El operador puede configurar un modelo multimodal/transcriptor distinto.
- **[Rate limits del proveedor o de la API]** → Concurrencia 1, reintentos acotados con backoff, `requests_per_minute`, presupuesto de pasos y tiempo por pregunta.
- **[Alucinaciones y Exact Match]** → Validación de formato, verificación de fuentes, respuesta limpia; no se garantiza puntuación.
- **[Gradio 6 vs 5.50 y OAuth]** → La plantilla oficial usa Gradio 5.25.2; `smolagents[gradio]` requiere `gradio>=5.14.0`. Se fijará una versión compatible y se probará OAuth en el Space antes de la evaluación oficial.

## Migration Plan

No hay datos ni código previos que migrar. El despliegue inicial consiste en publicar el Space (repositorio Git con `app.py`, `src/`, `requirements.txt`, README con YAML), configurar los secretos en Hugging Face Spaces y ejecutar la evaluación desde la interfaz. Rollback: al ser la primera versión, basta con revertir el commit o detener el Space; los datos de ejecución locales pueden eliminarse sin afectar al código.

## Open Questions

- **Versión de Gradio a fijar:** se implementa y prueba con 5.50.0 (línea de la plantilla oficial, con extra `oauth`); se verificará OAuth en el Space antes de la evaluación oficial. Si el Space impone otra versión compatible, se ajusta `sdk_version` y `requirements.txt` sin cambiar el contrato.
- **Procedencia de los archivos de las 5 tareas si el 404 persiste:** el operador decide si usa el buzón local con archivos de entrada legítimos o si espera la corrección del endpoint; no se usará ground truth.
