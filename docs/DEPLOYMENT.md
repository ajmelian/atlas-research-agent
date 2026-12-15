# Despliegue — ATLAS Research Agent

**Estado:** procedimiento propuesto para la fase de implementación. Aún no existe `app.py` ni `requirements.txt` ejecutables.

## 1. Requisitos

- Python 3.12+ (probado en desarrollo con 3.14; el Space declara `python_version: "3.12"`).
- Ubuntu local o Hugging Face Space con SDK Gradio y hardware CPU gratuito.
- Cuenta de Hugging Face para OAuth y, para el modelo, un token con permiso de Inference Providers o una API compatible con OpenAI.
- Opcional: clave de proveedor de búsqueda, modelo multimodal, backend de transcripción.

## 2. Instalación local (Ubuntu)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env    # editar sin commitear; nunca guardar secretos en Git
python app.py
```

- `app.py` inicia la interfaz Gradio en local. Sin `SPACE_ID`/`HF_TOKEN`/sesión local de HF, Gradio no puede montar el OAuth simulado y la interfaz omite el `LoginButton` (se muestra un aviso); pregunta personalizada, pregunta aleatoria, evaluación y exportación funcionan, y el envío oficial queda deshabilitado. Con `HF_TOKEN` o `hf auth login`, o en el Space, el `LoginButton` OAuth se activa automáticamente (`ATLAS_ENABLE_OAUTH=true/false` fuerza el comportamiento).
- Para el envío local puede definirse `SPACE_ID` si el Space público ya existe, pero el envío oficial está pensado para ejecutarse desde el Space con OAuth.

## 3. Variables de entorno

Todas las variables están documentadas en `.env.example` (sin valores reales). Valores por defecto implementados:

| Variable | Valores / defecto | Descripción |
|---|---|---|
| `ATLAS_MODEL_PROVIDER` | `openai_compatible` (defecto), `hf`, `litellm` | Proveedor del modelo de razonamiento |
| `ATLAS_MODEL_ID` | `deepseek-v4.1-flash` | Identificador del modelo |
| `ATLAS_API_BASE` | `https://opencode.ai/inference/go/openai/v1` | Endpoint para `openai_compatible` o LiteLLM |
| `ATLAS_API_KEY` | — | Clave del proveedor (secreto; `oc_sk_...` de OpenCode Console para el valor por defecto). Respaldo: `OPENAI_API_KEY` (openai_compatible) o `HF_TOKEN` (hf) |
| `ATLAS_USER_AGENT` | `atlas-research-agent/0.1` | User-Agent enviado al endpoint OpenAI-compatible |
| `ATLAS_MODEL_PROVIDER_NAME` | vacío | Subproveedor de HF Inference Providers (opcional) |
| `ATLAS_TEMPERATURE` | `0.0` | Temperatura de generación (0–2) |
| `ATLAS_MAX_TOKENS` | `4096` | Límite de tokens de salida |
| `ATLAS_MAX_STEPS` | `20` | Pasos máximos del agente (1–50) |
| `ATLAS_AGENT_TYPE` | `code` | `code` (`CodeAgent`) o `tool_calling` (`ToolCallingAgent`) |
| `ATLAS_PLANNING_INTERVAL` | vacío | Intervalo de planificación opcional de smolagents |
| `ATLAS_MAX_QUESTION_TIME_S` | `300` | Tiempo máximo por pregunta |
| `ATLAS_REQUESTS_PER_MINUTE` | `30` | Límite de tasa del proveedor |
| `ATLAS_EXECUTOR_TYPE` | `local` | `local` o `docker` (falla explícitamente si Docker no está disponible) |
| `ATLAS_AUTHORIZED_IMPORTS` | `math,statistics,re,json,datetime,collections,itertools,unicodedata` | Importaciones permitidas para `CodeAgent` |
| `ATLAS_RECOVERY_ENABLED` | `true` | Un intento de recuperación tras fallo de validación |
| `ATLAS_VISION_MODEL` / `ATLAS_VISION_API_BASE` / `ATLAS_VISION_API_KEY` | vacío | Override del modelo multimodal; por defecto reutiliza el modelo principal, que acepta imagen |
| `ATLAS_AUDIO_BACKEND` | `local` | `local` (faster-whisper CPU, gratuito), `openai_compatible` o `disabled` |
| `ATLAS_AUDIO_LOCAL_MODEL` / `ATLAS_AUDIO_LOCAL_DEVICE` / `ATLAS_AUDIO_LOCAL_COMPUTE_TYPE` | `base` / `cpu` / `int8` | Modelo local de transcripción y precisión |
| `ATLAS_AUDIO_API_BASE` | `https://router.huggingface.co/v1` | Endpoint `/audio/transcriptions` |
| `ATLAS_AUDIO_MODEL` | `openai/whisper-large-v3-turbo` | Modelo de transcripción |
| `ATLAS_AUDIO_API_KEY` | vacío (respaldo `HF_TOKEN`) | Secreto opcional del backend de audio por API |
| `ATLAS_AUDIO_LANGUAGE` | vacío | Idioma opcional para la transcripción |
| `ATLAS_GAIA_API_URL` | `https://agents-course-unit4-scoring.hf.space` | URL base de la API oficial |
| `ATLAS_GAIA_TIMEOUT_S` / `ATLAS_GAIA_MAX_RETRIES` | `30` / `2` | Timeout y reintentos de la API |
| `ATLAS_RUN_DIR` | `.atlas/runs` | Directorio de persistencia de ejecuciones |
| `ATLAS_MAX_DOWNLOAD_MB` | `20` | Tamaño máximo de descarga de archivos de tarea |
| `ATLAS_MAX_WEB_MB` / `ATLAS_MAX_WEB_CHARS` | `8` / `20000` | Límites de visita de páginas y PDF remotos |
| `ATLAS_MAX_PDF_PAGES` / `ATLAS_MAX_PDF_CHARS` | `50` / `100000` | Límites del lector PDF |
| `ATLAS_MAX_SHEET_ROWS` / `ATLAS_MAX_SHEET_COLS` | `50000` / `200` | Límites de hojas de cálculo |
| `ATLAS_MAX_ZIP_ENTRIES` / `ATLAS_MAX_ZIP_UNCOMPRESSED_MB` / `ATLAS_MAX_ZIP_RATIO` | `100` / `50` / `100` | Límites anti zip bomb |
| `ATLAS_MAX_IMAGE_MB` / `ATLAS_MAX_IMAGE_DIM` | `10` / `4096` | Límites de imagen |
| `ATLAS_MAX_AUDIO_MB` | `25` | Límite de audio |
| `ATLAS_SEARCH_PROVIDER` | `ddgs` | Proveedor de búsqueda web |
| `ATLAS_WIKIPEDIA_LANG` | `en` | Idioma de Wikipedia |
| `ATLAS_TOOL_OUTPUT_CHARS` | `20000` | Límite de salida de herramientas |
| `ATLAS_LOCAL_TASK_FILES_DIR` | vacío | Buzón opcional de archivos de entrada legítimos `<task_id>__<file_name>` si la API devuelve 404 |
| `ATLAS_PRICE_INPUT_PER_MTOK` / `ATLAS_PRICE_OUTPUT_PER_MTOK` | vacío | Precios opcionales en USD por millón de tokens (ambos o ninguno) |
| `ATLAS_LOG_LEVEL` | `INFO` | Nivel de log JSON |
| `ATLAS_OTEL_ENABLED` | `false` | Activa OpenTelemetry opcional |
| `ATLAS_ENABLE_OAUTH` | automático | Fuerza (`true`/`false`) el `LoginButton` OAuth; por defecto se activa con `SPACE_ID`/`HF_TOKEN`/token local de HF |
| `SPACE_ID` | inyectado por Hugging Face | Construye `agent_code` |
| `SPACE_HOST` | inyectado por Hugging Face | Informativo |

## 4. Despliegue en Hugging Face Spaces

**Estado 2026-12-15:** desplegado y en ejecución en `ajmelper/Final_Assignment_Template` con hardware gratuito **`zero-a10g`** (ZeroGPU), porque `cpu-basic` para Gradio devolvió HTTP 402 sin PRO. El Space está en estado `RUNNING`, con `ATLAS_API_KEY`, precios 0.15/0.60, `ATLAS_AUDIO_BACKEND=local` y `ATLAS_AUDIO_LOCAL_MODEL=base`, y verificado de extremo a extremo.

`zero-a10g` exige al menos una función `@spaces.GPU` al arrancar; `app.py` incluye el no-op `atlas_gpu_startup_noop` decorado con `@spaces.GPU` cuando el paquete `spaces` está disponible. El agente sigue ejecutándose en CPU.

1. Crear un Space Gradio público propiedad de `ajmelper` (o de la cuenta del operador), hardware gratuito **`zero-a10g`** (o `cpu-basic` si la cuenta tiene PRO). No seleccionar hardware de pago.
2. Subir el repositorio (o clonar el Space y copiar el proyecto) manteniendo `app.py` en la raíz.
3. Metadatos del README del Space:

```yaml
---
title: ATLAS Research Agent
emoji: 🧭
colorFrom: indigo
colorTo: blue
sdk: gradio
sdk_version: 5.50.0   # coincide con gradio[oauth]==5.50.0 en requirements.txt
python_version: "3.12"
app_file: app.py
pinned: false
hf_oauth: true
hf_oauth_expiration_minutes: 480
---
```

4. En **Settings → Variables and secrets** del Space, definir los secretos y variables no sensibles:
   - `ATLAS_API_KEY`: API key de OpenCode Console (`oc_sk_...`) con suscripción Go activa o saldo, para el modelo por defecto `deepseek-v4.1-flash` en `https://opencode.ai/inference/go/openai/v1`.
   - `HF_TOKEN` (opcional): token con permiso de Inference Providers para la transcripción de audio por el router de Hugging Face. Alternativamente, `ATLAS_AUDIO_API_KEY` + `ATLAS_AUDIO_API_BASE` + `ATLAS_AUDIO_MODEL`.
   - Variables no sensibles: `ATLAS_MODEL_ID`, `ATLAS_MODEL_PROVIDER`, `ATLAS_TEMPERATURE`, `ATLAS_MAX_TOKENS`, `ATLAS_MAX_STEPS`, `ATLAS_PRICE_INPUT_PER_MTOK=0.15`, `ATLAS_PRICE_OUTPUT_PER_MTOK=0.60` (precios de referencia verificados en el endpoint de modelos de Go; revisar tarifa vigente), límites y `ATLAS_OTEL_ENABLED`.
   - Nunca poner secretos en el README ni en el código.
5. Esperar a que el Space arranque y verificar en los logs que la configuración no sensible es correcta y que no hay secretos expuestos.
6. Probar OAuth, pregunta personalizada, pregunta aleatoria y una evaluación completa antes de enviar.
7. El envío oficial se realiza desde la interfaz con el botón independiente; la URL de código se construye con `SPACE_ID`.

## 5. Consideraciones de operación

- **Persistencia:** el disco del Space es efímero y se reinicia al reconstruir; las ejecuciones se guardan en `ATLAS_RUN_DIR` para reanudar dentro de la misma instancia. Exportar los resultados antes de reconstruir.
- **Tiempo de ejecución:** 20 preguntas con varios pasos pueden tardar decenas de minutos. Usar la cola de Gradio con concurrencia 1, progreso incremental y reanudación. Si el Space se durmiera o reiniciara, relanzar y pulsar Reanudar.
- **Rate limits:** si el proveedor devuelve 429, bajar `ATLAS_REQUESTS_PER_MINUTE` y `ATLAS_MAX_TOKENS`; los reintentos son acotados.
- **Endpoint de archivos:** `GET /files/{task_id}` devuelve 404 para las 5 tareas con archivo. El propietario aceptó las condiciones del dataset gated `gaia-benchmark/GAIA` y se descargaron solo los 5 archivos de entrada oficiales (`2023/validation/<file_name>`) al buzón local `.atlas/task_files/` (ignorado por Git; nunca se suben ni se incluye ground truth). Con `ATLAS_LOCAL_TASK_FILES_DIR` apuntando a ese directorio, `download_task_file` usa el archivo local como fallback si la API devuelve 404. En el run local esto permitió resolver 4 de las 5 tareas con archivo.
- **Audio:** el router de HF devolvió HTTP 402 sin créditos/PRO; por defecto se usa `faster-whisper` local en CPU (`base`, `int8`) con ffmpeg/`imageio-ffmpeg`. La API OpenAI-compatible queda como opción configurable.
- **Costes:** no se contrata infraestructura de pago. El uso del modelo puede tener coste según el proveedor; se muestra la estimación cuando hay tokens y precios configurados. Cualquier gasto requiere autorización expresa.

## 6. Verificación previa al envío

- [ ] `pytest`, `ruff check` y `mypy` en verde.
- [ ] Space público con OAuth funcional y `SPACE_ID` detectado.
- [ ] Secretos solo en Hugging Face Secrets; logs sin tokens.
- [ ] Pregunta sintética resuelta de extremo a extremo con el modelo real.
- [ ] Evaluación de 20 preguntas completada y exportada.
- [ ] Estado de `GET /files/{task_id}` documentado.
- [ ] Autorización explícita para el envío oficial y, si aplica, para el gasto del proveedor.
