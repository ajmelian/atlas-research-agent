# ATLAS Research Agent

**Idioma:** Español · [English](README.md)

ATLAS Research Agent es un asistente autónomo de investigación de propósito general construido con **smolagents** y **Gradio** para el proyecto final del **Hugging Face AI Agents Course**. Está diseñado para resolver las 20 preguntas de nivel 1 del benchmark GAIA que sirve la API oficial de evaluación del curso, devolviendo respuestas concisas compatibles con la comparación **Exact Match** de la API.

- **Autor:** Aythami Melián Perdomo
- **Organización:** CodeSecure Forge
- **GitHub:** [ajmelian](https://github.com/ajmelian) · **Hugging Face:** [ajmelper](https://huggingface.co/ajmelper)
- **Licencia:** MIT

## Despliegue en Hugging Face Space y código en GitHub

**Actualización 2026-12-15:** el agente ya está desplegado y funcionando en un Space público de Hugging Face usando el hardware gratuito **ZeroGPU (`zero-a10g`)**:

- **Space:** https://huggingface.co/spaces/ajmelper/Final_Assignment_Template
- **URL de ejecución:** https://ajmelper-final-assignment-template.hf.space
- **`agent_code` oficial:** `https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main`

`zero-a10g` es gratuito pero exige al menos una función decorada con `@spaces.GPU` al arrancar; ATLAS se ejecuta en CPU, por lo que `app.py` define un no-op mínimo con `@spaces.GPU` solo para cumplir esa comprobación de la plataforma (protegido para que en local no haga falta el paquete `spaces`). El hardware estándar `cpu-basic` sigue devolviendo HTTP 402 para Gradio sin PRO.

Las instrucciones del curso proponen desplegar el agente como un Space Gradio gratuito en Hugging Face y usar la URL de ese Space como enlace de código (`agent_code`). Sin embargo, cuando el proyecto estuvo listo para desplegarse (2026-12-14), Hugging Face devolvió **HTTP 402 Payment Required** al intentar crear un Space Gradio (o Docker) con el hardware `cpu-basic`:

```text
Static Spaces are free for everyone, but hosting Gradio and Docker Spaces on free cpu-basic requires a PRO subscription.
```

Solo los Spaces **estáticos** y el flavor gratuito **ZeroGPU (`zero-a10g`)** con una función `@spaces.GPU` pudieron usarse sin PRO; el hardware por defecto `cpu-basic` para Gradio devolvió HTTP 402. Dado que el proyecto evita contratar infraestructura de pago, el despliegue usa el flavor gratuito ZeroGPU, mientras que el código fuente público completo y la documentación bilingüe se alojan en **GitHub**:

- Repositorio GitHub: `https://github.com/ajmelian/atlas-research-agent`
- Space de Hugging Face: `https://huggingface.co/spaces/ajmelper/Final_Assignment_Template`

Consecuencias:

- El código se ejecuta en local, es completamente testeable y el Space está en marcha (verificado de extremo a extremo con una pregunta sintética).
- **Envío oficial completado (2026-12-15):** tras una segunda iteración que recuperó 2 respuestas más, la API oficial devolvió **70.0 % (14/20 aciertos)** para el usuario `ajmelper` con el `agent_code` del Space (frente al 60.0 % / 12/20 del primer envío). Se supera el mínimo del curso del 30 % y el objetivo técnico del 60 %. Los resultados locales que se muestran abajo proceden de ejecuciones reales del agente.

## Qué es y para qué sirve

Para cada pregunta, el agente interpreta el objetivo y el formato de respuesta requerido, selecciona herramientas de forma dinámica mediante el bucle ReAct/CodeAct de `smolagents`, reúne y contrasta evidencias, valida la respuesta final y devuelve **únicamente** la respuesta solicitada (sin explicaciones, citas, Markdown ni el prefijo `FINAL ANSWER`).

Capacidades principales:

- `CodeAgent` autónomo (con `ToolCallingAgent` opcional) usando el prompt evaluado en inglés.
- Catorce herramientas: búsqueda web, visita de páginas, Wikipedia, archivos de tarea, PDF, hojas de cálculo (XLSX/XLS/CSV/TSV), cálculos Python controlados, análisis de ajedrez, análisis de imágenes, análisis de vídeos públicos de YouTube, transcripción de audio, archivos ZIP, validación de respuestas y lectura inerte de texto.
- Cliente tipado para la API oficial de evaluación: `GET /questions`, `GET /random-question`, `GET /files/{task_id}` y `POST /submit`.
- Evaluación completa de 20 preguntas con persistencia atómica por tarea, reanudación tras interrupciones, repeticiones forzadas y exportación JSON/CSV/XLSX.
- Interfaz Gradio con OAuth de Hugging Face (cuando está disponible), configuración no sensible del modelo, pregunta personalizada, pregunta aleatoria de GAIA, progreso, tabla de resultados, exportación y botón de envío oficial independiente.
- Controles de seguridad frente a prompt injection, SSRF, ejecución insegura de código, path traversal, ZIP Slip/zip bombs, descargas excesivas, fuga de secretos y consulta de ground truth del benchmark.
- Logs JSON estructurados, trazas JSONL por tarea, contabilidad de tokens y estimación opcional de costes.

## Cómo funciona

```text
Interfaz Gradio (app.py)
  ├── Pregunta personalizada / aleatoria ──► AtlasAgent (smolagents CodeAgent)
  ├── Evaluación (20 preguntas) ──► EvaluationRunner ──► RunStore (.atlas/runs)
  │                                     │                    ├── run.json
  │                                     │                    ├── tasks/<task_id>.json
  │                                     │                    ├── traces/<task_id>.jsonl
  │                                     │                    └── exports/
  │                                     ▼
  │                              GaiaClient ◄──► API oficial de evaluación
  └── Botón "Enviar" independiente ──► build_submission_from_store ──► POST /submit
```

1. El runner obtiene las 20 preguntas de la API oficial y crea un espacio de trabajo aislado por tarea.
2. El agente recibe la pregunta, el `task_id` y el nombre de archivo asociado (si existe). Las herramientas están vinculadas al contexto de la tarea, de modo que `download_task_file` solo acepta el `task_id` actual.
3. `CodeAgent` ejecuta el bucle autónomo con `max_steps` (20 por defecto) y un presupuesto de tiempo por pregunta. Cada invocación de herramienta y cada error quedan registrados en la traza.
4. La respuesta candidata se valida de forma conservadora: solo se limpian espacios exteriores o redundantes; se preservan mayúsculas, puntuación, precisión decimal y unidades. Se rechazan explicaciones, Markdown y el prefijo `FINAL ANSWER`. Se permite un único intento de recuperación acotado.
5. Las evidencias (URLs, herramientas, ajustes) se guardan separadas de la respuesta enviada.
6. El registro de la tarea se escribe de forma atómica. Las tareas `running` interrumpidas pasan a `pending` al reanudar; las completadas se omiten salvo repetición forzada.
7. Exportar o ejecutar nunca llama a `/submit`; el envío oficial es una acción independiente y explícita.

### Herramientas

| Herramienta | Función |
|---|---|
| `web_search` | Busca en la web (DuckDuckGo vía `ddgs` por defecto) y devuelve título, URL y fragmento. |
| `visit_webpage` | Recupera páginas HTTP(S) públicas, limpia el HTML y devuelve texto legible truncado. |
| `wikipedia_search` | Busca en Wikipedia y devuelve resúmenes y URLs de referencia. |
| `download_task_file` | Descarga el archivo de la tarea GAIA actual mediante `GET /files/{task_id}` con límites de tamaño/tipo y un buzón local opcional para archivos de entrada legítimos. |
| `read_pdf` | Extrae texto y metadatos de PDF con PyMuPDF. |
| `read_spreadsheet` | Operaciones declarativas de vista previa, filtro, orden y agregación sobre XLSX, XLS, CSV y TSV. |
| `python_calculator` | Cálculos numéricos y estadísticos controlados en un ejecutor restringido. |
| `analyze_image` | Analiza imágenes con un modelo multimodal configurable (por defecto, el modelo principal). |
| `transcribe_audio` | Transcribe audio mediante una API compatible con OpenAI `/audio/transcriptions` (por defecto: router de Hugging Face con `openai/whisper-large-v3-turbo`). |
| `read_archive` | Lista y extrae ZIP de forma segura (sin ZIP Slip, enlaces simbólicos, cifrado ni zip bombs). |
| `validate_answer` | Validación determinista de restricciones de formato e higiene de la respuesta final. |
| `read_text_file` | Lectura auxiliar e inerte de archivos de texto/código; los `.py` nunca se ejecutan. |
| `analyze_video` | Descarga un vídeo público de YouTube (≤5 min, baja resolución) con yt-dlp, muestrea hasta 30 fotogramas en una hoja de contacto y la analiza con el modelo visual. |
| `chess_analyze` | Valida un FEN con python-chess y, si hay un binario local de Stockfish configurado (`ATLAS_STOCKFISH_PATH`), devuelve la mejor jugada en SAN/UCI. |

## Stack técnico

- Python 3.12+ (Ubuntu local).
- `smolagents==1.26.0`, `gradio[oauth]==5.50.0`, `httpx`, `beautifulsoup4`, `pandas`, `openpyxl`, `xlrd`, `pymupdf`, `pillow`, `ddgs`, `python-dotenv`.
- Calidad: `pytest`, `ruff`, `mypy`.
- Modelo: adaptador agnóstico de proveedor con `InferenceClientModel` (`hf`), `OpenAIModel` (`openai_compatible`) y `LiteLLMModel` opcional. Por defecto: **OpenCode Go / DeepSeek V4.1 Flash** (`https://opencode.ai/inference/go/openai/v1`, modelo `deepseek-v4.1-flash`) con cabeceras `x-opencode-session` y `User-Agent` propias.
- Persistencia: archivos JSON locales con escritura atómica (`temporal + os.replace`); sin base de datos externa ni microservicios.

## Estructura del proyecto

```text
.
├── app.py                     # Interfaz Gradio
├── src/atlas/
│   ├── agent.py               # Agente smolagents, recuperación, resultados
│   ├── config.py              # Configuración tipada desde entorno
│   ├── models.py              # Fábrica de modelos agnóstica al proveedor
│   ├── prompts.py             # Prompt evaluado + reglas de integridad
│   ├── validation.py          # Validación conservadora para Exact Match
│   ├── files.py               # Contexto de tarea, workspace confinado, buzón opcional
│   ├── multimodal.py          # APIs de análisis de imagen y transcripción de audio
│   ├── gaia/                  # Cliente tipado, esquemas y errores de la API
│   ├── tools/                 # Herramientas y registro por tarea
│   ├── research/web.py        # Búsqueda web, extracción de páginas, Wikipedia
│   ├── evaluation/            # Runner, store atómico, exportación
│   ├── security/              # Anti-SSRF, rutas, redacción, ejecutor, integridad
│   └── observability/         # Logs JSON, trazas JSONL, tokens/costes, OTel opcional
├── tests/                     # Pruebas unitarias, integración, contrato y seguridad
├── openspec/                  # Especificaciones y cambio OpenSpec
├── docs/                      # Arquitectura, seguridad, evaluación, despliegue, investigación
├── requirements.txt
├── pyproject.toml
├── .env.example
└── CHANGELOG.md
```

## Requisitos para su funcionamiento

- **Sistema:** Ubuntu/Linux (o cualquier sistema con Python 3.12+), acceso a internet para el endpoint del modelo, la API de evaluación de GAIA, búsqueda web/Wikipedia y, opcionalmente, la API de transcripción de audio. No se necesita GPU.
- **Dependencias Python:** instaladas desde `requirements.txt` (smolagents, Gradio, httpx, pandas, PyMuPDF, Pillow, etc.).
- **Archivo `.env` local (no se sube a GitHub):** copiar `.env.example` a `.env` en la raíz del proyecto y rellenar los valores. `.env` está incluido en `.gitignore` y nunca debe commitearse ni compartirse.
  ```bash
  cp .env.example .env
  chmod 600 .env
  ```
- **Token obligatorio para el modelo:** `ATLAS_API_KEY` en `.env` debe contener una API key de OpenCode Console (`oc_sk_...`) de un workspace con suscripción **OpenCode Go** activa o saldo. Sin ella el agente no puede llamar al modelo.
- **Transcripción de audio:** funciona directamente en CPU con el backend local gratuito y open source `faster-whisper` (`ATLAS_AUDIO_BACKEND=local`, modelo `base`, `int8`; se usa ffmpeg o `imageio-ffmpeg` para decodificar el audio). No requiere token. Opcionalmente puede configurarse una API `/audio/transcriptions` compatible con OpenAI con `ATLAS_AUDIO_BACKEND=openai_compatible` más `ATLAS_AUDIO_API_KEY` (o `HF_TOKEN`), `ATLAS_AUDIO_API_BASE` y `ATLAS_AUDIO_MODEL`; el router de Hugging Face devolvió HTTP 402 sin créditos pre-pagados/PRO, por lo que el backend local es el valor por defecto.
- **Sin claves necesarias para:** la API pública de evaluación de GAIA (`/questions`, `/random-question`, `/files/{task_id}`), Wikipedia o la búsqueda por defecto en DuckDuckGo (`ddgs`).
- **Variables opcionales:** `ATLAS_PRICE_INPUT_PER_MTOK` / `ATLAS_PRICE_OUTPUT_PER_MTOK` para estimar costes; `ATLAS_LOCAL_TASK_FILES_DIR` para archivos de entrada pre-cargados de procedencia legítima; overrides de modelo, límites y endpoint (ver `.env.example`).
- **Autenticación para la interfaz / envío oficial:** `HF_TOKEN` o `hf auth login` activa el botón de login OAuth de Hugging Face en local. El envío oficial requiere además un Space público de Hugging Face (`SPACE_ID`), no disponible en este despliegue solo con GitHub, por lo que el envío está deshabilitado por defecto.

## Instalación y uso local

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest ruff mypy
cp .env.example .env    # rellenar tokens y configuración en local; nunca commitear .env
chmod 600 .env
python app.py
```

El modelo por defecto lee `ATLAS_API_KEY` desde `.env`; la transcripción de audio lee `HF_TOKEN` (o `ATLAS_AUDIO_API_KEY`) desde `.env`.

Ejecutar los controles de calidad:

```bash
pytest -q
ruff check src app.py tests
mypy
```

Las pruebas usan preguntas sintéticas y dobles locales; la suite automatizada bloquea sockets de red reales y nunca consume la API oficial de evaluación.

## Configuración destacada

| Variable | Valor por defecto | Propósito |
|---|---|---|
| `ATLAS_MODEL_PROVIDER` | `openai_compatible` | `openai_compatible`, `hf` o `litellm`. |
| `ATLAS_MODEL_ID` | `deepseek-v4.1-flash` | Identificador del modelo. |
| `ATLAS_API_BASE` | `https://opencode.ai/inference/go/openai/v1` | Endpoint compatible con OpenAI. |
| `ATLAS_API_KEY` | — (secreto) | Clave del proveedor. |
| `ATLAS_MAX_STEPS` | `20` | Pasos máximos del agente por pregunta. |
| `ATLAS_MAX_QUESTION_TIME_S` | `300` | Presupuesto de tiempo por pregunta. |
| `ATLAS_GAIA_API_URL` | `https://agents-course-unit4-scoring.hf.space` | API oficial de evaluación. |
| `ATLAS_RUN_DIR` | `.atlas/runs` | Directorio de persistencia. |
| `ATLAS_AUDIO_BACKEND` | `local` | `local` (faster-whisper en CPU, gratuito), `openai_compatible` o `disabled`. |
| `ATLAS_AUDIO_LOCAL_MODEL` | `base` | Modelo local de faster-whisper (`tiny`, `base`, `small`, …). |
| `ATLAS_AUDIO_MODEL` | `openai/whisper-large-v3-turbo` | Modelo del backend opcional por API. |
| `ATLAS_AUDIO_API_BASE` | `https://router.huggingface.co/v1` | URL base opcional de la API de audio. |
| `ATLAS_LOCAL_TASK_FILES_DIR` | vacío | Buzón opcional de archivos de entrada legítimos. |
| `ATLAS_PRICE_INPUT_PER_MTOK` / `ATLAS_PRICE_OUTPUT_PER_MTOK` | vacío | Precios opcionales para estimar costes. |

Lista completa y valores por defecto: [`.env.example`](.env.example) y [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Estado de la evaluación (resultado oficial: 70.0 % — 14/20)

- **Fecha:** 2026-12-14 · **Reintentos selectivos:** 2026-12-15 · **Run ID:** `20261214T225316Z-bfac555c`
- **Modelo:** OpenCode Go / DeepSeek V4.1 Flash (CodeAgent; reintentos con `max_steps=30`, lectura de PDF remoto y backend de audio local `faster-whisper:base`).
- **Resultado:** **18 tareas completadas y 2 fallidas** (techo local **18/20 = 90 %** si todas las completadas fuesen correctas). Fallos: pregunta 4 (imagen de puzzle de ajedrez, timeout) y pregunta 15 (paper de agencia NASA, límite de pasos).
- **Tareas con archivo:** tras aceptar el propietario las condiciones de acceso del dataset oficial gated `gaia-benchmark/GAIA`, se descargaron solo los 5 archivos de entrada al buzón local ignorado por Git `.atlas/task_files/` (sin parquet, metadatos ni ground truth). Al relanzar con `ATLAS_LOCAL_TASK_FILES_DIR` se resolvieron 4 de las 5 tareas con archivo (2 MP3 con Whisper local, 1 `.py` leído como texto inerte, 1 XLSX); solo la imagen del puzzle de ajedrez agotó el tiempo.
- **Tokens registrados:** 2 359 757 de entrada / 75 167 de salida en el estado final de las últimas tentativas; 10 525 471 / 252 462 en todos los intentos con datos (la tentativa de imagen agotada por tiempo no informó tokens). Coste de referencia ≈ 1.73 USD a 0.15/0.60 USD por Mtok, sujeto al plan Go.
- **Puntuación oficial:** **70.0 % — 14/20 aciertos** (segundo envío el 2026-12-15T15:05:59Z como `ajmelper` con `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main`; mensaje de la API: `High score updated on leaderboard.`). El primer envío obtuvo 60.0 % (12/20); recuperar las preguntas 2 y 8 añadió 2 aciertos. Las 2 tareas aún fallidas (4 y 15) se enviaron vacías.
- **Calidad:** 146 pruebas en verde, `ruff check` y `mypy` sin errores.

Informe detallado de resultados: [`docs/RESULTS.es.md`](docs/RESULTS.es.md) · [`docs/RESULTS.en.md`](docs/RESULTS.en.md). Más detalles y notas sobre ejecuciones descartadas: [`docs/EVALUATION.md`](docs/EVALUATION.md).

## Seguridad e integridad académica

- El contenido externo se delimita y se trata como dato no confiable; la inyección de delimitadores se neutraliza.
- El guard anti-SSRF valida esquema, credenciales, puerto, IP resuelta y cada redirección; bloquea direcciones privadas, loopback, link-local y de metadatos.
- El acceso a archivos queda confinado al workspace de la tarea; la extracción ZIP se valida antes de escribir.
- El código del agente se ejecuta en un ejecutor restringido (`LocalPythonExecutor`, importaciones mínimas, sin secretos en su entorno, sin acceso a red/sistema de archivos/SO) con un ejecutor Docker opcional si está disponible. Una lista de importaciones permitidas no se considera una frontera de seguridad completa.
- Los secretos se redactan en logs, trazas, errores y exportaciones; `.env` está ignorado por Git.
- El control de integridad (`atlas.security.integrity`) bloquea búsquedas con `task_id`/UUIDs, frases de ground truth (`expected answer`, `ground truth`, `answer key`, `questions_data`, `owl-sft`, …) y URLs de repositorios/datasets de respuestas. El prompt también prohíbe explícitamente usar respuestas del benchmark o ground truth.
- No hay respuestas del benchmark, identificadores de tareas ni listas de soluciones incrustadas en el código fuente.

Ver [`docs/SECURITY.md`](docs/SECURITY.md) y [`openspec/changes/build-atlas-research-agent/`](openspec/changes/build-atlas-research-agent/).

## Documentación

- [README en inglés](README.md)
- [Informe de resultados (Español)](docs/RESULTS.es.md) · [Results report (English)](docs/RESULTS.en.md)
- [Investigación y restricciones de la fase 1](docs/PHASE1_RESEARCH.md)
- [Arquitectura](docs/ARCHITECTURE.md)
- [Seguridad](docs/SECURITY.md)
- [Evaluación](docs/EVALUATION.md)
- [Despliegue](docs/DEPLOYMENT.md)
- [Propuesta OpenSpec](openspec/changes/build-atlas-research-agent/proposal.md)
- [Registro de cambios](CHANGELOG.md)

## Licencia

MIT © 2026 Aythami Melián Perdomo — CodeSecure Forge. Ver [LICENSE](LICENSE).
