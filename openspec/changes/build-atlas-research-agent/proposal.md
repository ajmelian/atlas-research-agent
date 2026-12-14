## Why

El proyecto final del AI Agents Course de Hugging Face exige un agente autónomo que resuelva las 20 preguntas de nivel 1 del subconjunto GAIA evaluado por la API oficial y obtenga al menos un 30 % de Exact Match para superar el curso. El repositorio está vacío y todavía no existe un contrato verificable de comportamiento, seguridad ni evaluación que permita implementar con SDD/TDD sin improvisar ni comprometer la integridad académica.

## What Changes

- Se define el contrato de comportamiento de **ATLAS Research Agent**, un agente autónomo basado en `smolagents` (`CodeAgent` como motor principal y `ToolCallingAgent` como alternativa justificada) con selección dinámica de herramientas y ciclo ReAct/CodeAct.
- Se especifican once herramientas obligatorias con límites de seguridad y contratos de entrada/salida observables: búsqueda web, visita de páginas, Wikipedia, descarga de archivos de tarea, lectura de PDF, hojas de cálculo, calculadora Python controlada, análisis de imágenes, transcripción de audio, lectura de archivos ZIP y validación de respuestas.
- Se define un cliente tipado para la API oficial de evaluación (`GET /questions`, `GET /random-question`, `GET /files/{task_id}`, `POST /submit`) basado en el contrato OpenAPI 0.1.0 verificado.
- Se especifica la estrategia de respuesta compatible con Exact Match, manteniendo las evidencias separadas de la respuesta enviada.
- Se especifica la ejecución completa de las 20 preguntas con persistencia por tarea, reanudación de ejecuciones interrumpidas y exportación de resultados, separando la ejecución del envío oficial.
- Se define la interfaz Gradio con autenticación OAuth de Hugging Face, prueba de pregunta personalizada, pregunta aleatoria, evaluación completa, progreso, tabla de resultados, métricas, exportación y botón independiente de envío.
- Se establecen controles de seguridad OWASP para agentes (prompt injection, SSRF, ejecución de código, path traversal, ZIP Slip, descargas y recursos descontrolados, secretos, archivos maliciosos) y la política de integridad académica.
- Se define la observabilidad (trazas estructuradas, tokens y coste cuando existan datos) y el despliegue local y en Hugging Face Spaces con hardware CPU gratuito.
- **No se modifica ningún comportamiento existente**: el repositorio no contiene implementación previa.

## Capabilities

### New Capabilities

- `agent-core`: configuración agnóstica al proveedor del modelo, bucle autónomo de `smolagents`, prompt del agente evaluado, contexto por pregunta, recuperación ante errores y presupuestos acotados.
- `research-tools`: contrato observable de las once herramientas obligatorias y su comportamiento ante errores y límites.
- `gaia-api-client`: integración con la API oficial de evaluación, obtención de preguntas, descarga de archivos, construcción del envío y resiliencia de red.
- `answer-validation`: cumplimiento del formato solicitado, preservación de Exact Match, higiene de la respuesta final y separación de evidencias.
- `evaluation-persistence`: ejecución de las 20 preguntas, checkpoint y reanudación, métricas por tarea, exportación y separación entre ejecutar y enviar.
- `gradio-interface`: interfaz ATLAS Research Agent con autenticación, configuración no sensible del modelo, modos de prueba, evaluación, tabla de progreso, exportación y envío independiente.
- `security-controls`: resistencia a prompt injection, SSRF, aislamiento y límites de ejecución de código, seguridad de archivos y archivos comprimidos, gestión de secretos, límites de recursos e integridad académica.
- `observability`: trazas estructuradas y contabilidad de tokens y costes sin filtrar información sensible.
- `deployment`: configuración por variables de entorno, ejecución local en Ubuntu y despliegue en Hugging Face Spaces con CPU gratuito y controles de calidad.

### Modified Capabilities

Ninguna.

## Impact

- **Código nuevo**: `app.py`, `src/atlas/**`, `tests/{unit,integration,contract,security}/**`.
- **Documentación**: `README.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/EVALUATION.md`, `docs/DEPLOYMENT.md`, `CHANGELOG.md`, `LICENSE`.
- **Configuración**: `requirements.txt`, `pyproject.toml`, `.env.example`, `.gitignore`, `README.md` con metadatos YAML del Space.
- **Dependencias externas**: `smolagents==1.26.0` (verificada), `gradio` (5.50.0 o 6.x, a fijar en implementación), `httpx`, `beautifulsoup4`, `pandas`, `openpyxl`, `pymupdf`, `pillow`, `ddgs`, `pytest`, `ruff`, `mypy`; extras opcionales `litellm`, `openai`, `faster-whisper`/transcriptor configurable y OpenTelemetry.
- **APIs externas**: API oficial de evaluación `https://agents-course-unit4-scoring.hf.space` (OpenAPI 0.1.0) y un proveedor de inferencia configurable (HF Inference Providers por defecto, OpenAI-compatible o LiteLLM).
- **Riesgo bloqueante detectado**: `GET /files/{task_id}` devuelve HTTP 404 para las 5 tareas con archivo asociado en el momento de la verificación (2026-12-14). Ver `docs/PHASE1_RESEARCH.md`.
- **Sin costes contratados**: no se aprovisiona infraestructura de pago; el uso de APIs de pago requiere autorización expresa.
