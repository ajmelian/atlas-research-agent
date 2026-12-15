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
  - Configuración tipada por entorno (`atlas.config`) con modelo por defecto OpenCode Go / DeepSeek V4.1 Flash; backend de audio local gratuito opcional (ver cambios posteriores).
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
- Pruebas unitarias adicionales para `files`, `evaluation.store`, helpers de la interfaz, logging JSON, filtrado de integridad y audio local (146 pruebas en total).
- Documentos de resultados bilingües: `docs/RESULTS.es.md` y `docs/RESULTS.en.md`.
- README bilingüe (inglés en `README.md`, español en `README.es.md`) con requisitos, tokens en `.env`, funcionamiento y estado del despliegue.
- **Tercera iteración (2026-12-15):** cabeceras de navegador en `visit_webpage`, salidas JSON limpias con `untrusted: true`, herramientas `analyze_video` (yt-dlp + ffmpeg + modelo visual) y `chess_analyze` (python-chess + Stockfish opcional), `chess` en importaciones permitidas, `ATLAS_CODE_TIMEOUT_S=180`, prompt de parseo JSON/vídeo/ajedrez y modelo alternativo `qwen3.8-flash` para reintentos. 157 pruebas en verde.
- Segundo envío oficial: **70.0 % (14/20 aciertos)**, 2026-12-15T15:05:59Z; estado local 18 completadas / 2 fallidas (preguntas 4 y 15 vacías).
- **Skills:** instalada la skill global `hf-cli` en `~/.agents/skills/hf-cli` y CLI `hf` 2.7.0 para gestionar Spaces y repositorios de Hugging Face.
- **Despliegue en Hugging Face Space:** `ajmelper/Final_Assignment_Template` en hardware gratuito `zero-a10g` (ZeroGPU), no-op `@spaces.GPU` en `app.py`, secreto `ATLAS_API_KEY` y variables de precio/audio configurados en el Space; verificado de extremo a extremo con `12 * 12` → `144` en 2.5 s.
- Backend de audio local gratuito por defecto con `faster-whisper` (`base`, CPU, `int8`) y decodificación vía ffmpeg/`imageio-ffmpeg`; la API OpenAI-compatible `/audio/transcriptions` queda como opción (el router de HF devolvió HTTP 402 sin créditos/PRO).
- Buzón local `.atlas/task_files/` (ignorado por Git) con los 5 archivos de entrada oficiales descargados de `gaia-benchmark/GAIA` tras aceptar el propietario las condiciones del dataset gated; sin parquet, metadatos ni ground truth.
- Reintento de las 5 tareas con archivo usando `ATLAS_LOCAL_TASK_FILES_DIR`: 4 completadas (2 audio, 1 `.py` inerte, 1 XLSX) y 1 fallida (imagen de puzzle de ajedrez, timeout de 700 s).

### Fixed

- Herramientas personalizadas: añadido `super().__init__()` en todos los `Tool` para inicializar `is_initialized` (antes fallaban al invocarse desde `CodeAgent`).
- Integridad académica: nueva política `atlas.security.integrity` y prompt reforzado que bloquean búsquedas con `task_id`/UUIDs, frases de respuestas y URLs de ground truth/repositorios de soluciones; `web_search` filtra resultados que apunten a esas fuentes o contengan el `task_id`.
- `max_steps` por defecto aumentado de 12 a 20.

### Changed

- `visit_webpage` extrae texto de PDF remotos (`application/pdf`) usando PyMuPDF; `ATLAS_MAX_WEB_MB` pasa a 8 por defecto.
- Reintento selectivo de las 6 tareas de texto fallidas con `max_steps=30`: 3 recuperadas (preguntas 1, 5 y 16).
- Estado final del run `20261214T225316Z-bfac555c`: **18 completadas / 2 fallidas** (techo local **90 %**): fallan las preguntas 4 (imagen de puzzle de ajedrez) y 15 (paper NASA). Enviado a la API oficial: **70.0 % (14/20)**.

### Verified

- `pytest` (157 pruebas), `ruff check` y `mypy` en verde en local.
- `python app.py` arranca en local; en el Space está `RUNNING` con OAuth activado y `GET /config` correcto.
- Prueba real local con OpenCode Go / `deepseek-v4.1-flash`: `17 * 23` → `391`.
- Prueba real en el Space desplegado: `12 * 12` → `144` (2.5 s, 3 719/35 tokens, coste `$0.0006`).
- Prueba real de transcripción local: MP3 de tarea transcrito con `faster-whisper:base` en ~2.6 s.
- Evaluación local real de 20 preguntas (run `20261214T225316Z-bfac555c`): 18 completadas, 2 fallidas, 0 evidencias de ground truth en el estado final; exportada a JSON/CSV/XLSX.
- Envíos oficiales: **60.0 % (12/20)** el 2026-12-15T12:34:17Z y **70.0 % (14/20)** el 2026-12-15T15:05:59Z; supera el mínimo del 30 % y el objetivo del 60 %.
- `GET /files/{task_id}` sigue devolviendo 404 para las 5 tareas con archivo (re-verificado el 2026-12-14); recuperadas a través del buzón local con archivos oficiales de entrada.

### Known issues / pending

- **Envío oficial completado:** segundo envío 2026-12-15T15:05:59Z, usuario `ajmelper`, `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main`; puntuación oficial **70.0 % (14/20 aciertos)**; `High score updated on leaderboard.` Las 2 tareas fallidas (4 y 15) se enviaron vacías. Primer envío: 60.0 % (12/20).
- 2 tareas siguen fallando: pregunta 4 (imagen de puzzle de ajedrez) y pregunta 15 (paper NASA).
- El Space se ejecuta en hardware gratuito `zero-a10g` con un no-op `@spaces.GPU`; `cpu-basic` para Gradio requiere PRO (HTTP 402).
- No se han subido `.env`, `.atlas/` ni los archivos de tarea al repositorio de GitHub ni al Space.
