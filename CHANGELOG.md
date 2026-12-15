# Changelog

Todos los cambios relevantes de ATLAS Research Agent se documentan en este archivo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el versionado semántico.

## [Unreleased]

### Added

- **Fase 1 (especificación):**
  - OpenSpec (`spec-driven`) con el cambio `build-atlas-research-agent`: propuesta, diseño, 9 capacidades, 53 requisitos y plan de tareas.
  - Documentación `docs/PHASE1_RESEARCH.md`, `ARCHITECTURE.md`, `SECURITY.md`, `EVALUATION.md`, `DEPLOYMENT.md`.
  - Verificación del contrato OpenAPI 0.1.0 de la API oficial y de la plantilla de Hugging Face.
- **Fase 2 (implementación TDD):**
  - Configuración tipada por entorno (`atlas.config`) con modelo por defecto OpenCode Go / DeepSeek V4.1 Flash y audio por API OpenAI-compatible (router de HF, Whisper).
  - Adaptador de modelos (`InferenceClientModel`, `OpenAIModel`, `LiteLLMModel`) con cabeceras `x-opencode-session` y `User-Agent`.
  - Agente `AtlasAgent` sobre `smolagents` (`CodeAgent` / `ToolCallingAgent`), prompt evaluado, recuperación acotada, captura de `RunResult`, tokens y coste.
  - Herramientas: `web_search`, `visit_webpage`, `wikipedia_search`, `download_task_file`, `read_pdf`, `read_spreadsheet`, `python_calculator`, `analyze_image`, `transcribe_audio`, `read_archive`, `validate_answer` y `read_text_file` auxiliar.
  - Cliente GAIA tipado con reintentos acotados, streaming con límite de tamaño y errores tipados.
  - Validación conservadora para Exact Match y evidencias separadas de la respuesta.
  - Evaluación de 20 preguntas con persistencia atómica, reanudación, repetición forzada, exportación JSON/CSV/XLSX y envío oficial separado.
  - Seguridad: anti-SSRF, confinamiento de rutas, ZIP seguro, redacción de secretos, ejecutor restringido, límites de recursos, buzón local opcional de archivos de entrada.
  - Observabilidad: logs JSON, trazas JSONL, contabilidad de tokens/costes y OpenTelemetry opcional.
  - Interfaz Gradio (`app.py`) con OAuth condicional (Space/login HF), configuración no sensible, pregunta personalizada, pregunta aleatoria, evaluación con progreso, tabla, exportación y envío independiente.
  - Suite de pruebas (unitarias, integración, contrato, seguridad) con bloqueo de red real y dobles locales.
- Pruebas unitarias adicionales para `files`, `evaluation.store`, helpers de la interfaz y logging JSON (144 pruebas en total).
- Documentos de resultados bilingües: `docs/RESULTS.es.md` y `docs/RESULTS.en.md`.
- README bilingüe (inglés en `README.md`, español en `README.es.md`) con requisitos, tokens en `.env`, funcionamiento y nota sobre la limitación de Hugging Face Spaces y el uso de GitHub.
- **Skills:** instalada la skill global `hf-cli` en `~/.agents/skills/hf-cli` y CLI `hf` 2.7.0 para gestionar Spaces y repositorios de Hugging Face.

### Fixed

- Herramientas personalizadas: añadido `super().__init__()` en todos los `Tool` para inicializar `is_initialized` (antes fallaban al invocarse desde `CodeAgent`).
- Integridad académica: nueva política `atlas.security.integrity` y prompt reforzado que bloquean búsquedas con `task_id`/UUIDs, frases de respuestas y URLs de ground truth/repositorios de soluciones.
- `max_steps` por defecto aumentado de 12 a 20.

### Added

- Backend de audio local gratuito por defecto con `faster-whisper` (CPU, `int8`, modelo `base`) y decodificación vía ffmpeg/`imageio-ffmpeg`; la API OpenAI-compatible `/audio/transcriptions` sigue siendo opcional (el router de HF devolvió HTTP 402 sin créditos/PRO).
- Buzón local `.atlas/task_files/` (ignorado por Git) con los 5 archivos de entrada oficiales descargados de `gaia-benchmark/GAIA` tras aceptar el propietario las condiciones del dataset gated; sin parquet, metadatos ni ground truth.
- Reintento de las 5 tareas con archivo usando `ATLAS_LOCAL_TASK_FILES_DIR`: 4 completadas (2 audio, 1 `.py` inerte, 1 XLSX) y 1 fallida (imagen de puzzle de ajedrez, timeout de 700 s).
- 146 pruebas en verde (nueva prueba del backend local de audio y del filtrado de resultados).

### Changed

- `visit_webpage` extrae texto de PDF remotos (`application/pdf`) usando PyMuPDF, con los mismos límites de tamaño/tiempo; `ATLAS_MAX_WEB_MB` pasa a 8 por defecto.
- `web_search` filtra resultados de búsqueda que apunten a repositorios/datasets de respuestas o que contengan el `task_id` en título, URL o fragmento.
- Reintento selectivo de las 6 tareas de texto fallidas con `max_steps=30`: 3 recuperadas.
- Estado final del run: **16 completadas / 4 fallidas** (techo local 80 %): fallan las preguntas 2 (YouTube), 4 (imagen de ajedrez), 8 (LibreTexts) y 15 (paper NASA).

### Verified

- `pytest` (146 pruebas), `ruff check` y `mypy` en verde en local.
- `python app.py` arranca en local (OAuth omitido sin sesión HF; en Space se activa con `hf_oauth: true`).
- Prueba real con OpenCode Go / `deepseek-v4.1-flash`: pregunta sintética `17 * 23` → `391`.
- Evaluación local real de 20 preguntas (run `20261214T225316Z-bfac555c`): 16 completadas, 4 fallidas, 0 evidencias de ground truth en el estado final; exportada a JSON/CSV/XLSX. No enviada a la API oficial.
- `GET /files/{task_id}` sigue devolviendo 404 para las 5 tareas con archivo (re-verificado el 2026-12-14).
- Descarga de los 5 archivos de entrada desde `gaia-benchmark/GAIA` (solo archivos de `2023/validation/`) tras aceptar el propietario las condiciones del dataset gated. No se accedió a ground truth; los archivos quedan en `.atlas/task_files/` (ignorado por Git).
- Intento de crear el Space Gradio `ajmelper/ATLAS-Research-Agent`: HTTP 402 (HF exige PRO para Gradio/Docker en `cpu-basic`); no se contrató nada.

### Known issues / pending

- Envío oficial pendiente: requiere un Space público (HF PRO) como `agent_code`; `SPACE_ID` no disponible en local.
- `GET /files/{task_id}` devuelve 404 en la verificación; ver propuestas en `docs/PHASE1_RESEARCH.md`.
- 4 tareas siguen fallando: pregunta 2 (vídeo de YouTube), pregunta 4 (imagen de puzzle de ajedrez, timeout 700 s), pregunta 8 (LibreTexts) y pregunta 15 (paper NASA).
