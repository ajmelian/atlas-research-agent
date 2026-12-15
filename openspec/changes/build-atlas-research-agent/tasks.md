## 1. Bootstrap del proyecto y controles de calidad

- [x] 1.1 Inicializar OpenSpec y redactar proposal, specs, design y tasks; validar con `openspec validate build-atlas-research-agent --strict` (REQ-DEP-04).
- [x] 1.2 Crear la estructura de directorios (`src/atlas/...`, `tests/{unit,integration,contract,security}`) y los archivos base `pyproject.toml`, `requirements.txt`, `.gitignore`, `.env.example`, `LICENSE`, `CHANGELOG.md`, `README.md`; verificar que `ruff check`, `mypy` y `pytest --collect-only` se ejecutan (REQ-DEP-01, REQ-DEP-02).
- [x] 1.3 Configurar `pytest` (marcadores `unit`, `integration`, `contract`, `security`, `slow`; sin red por defecto) y un fixture que bloquee peticiones HTTP reales en pruebas; verificar que una prueba de humo pasa y que una petición real no bloqueada falla (REQ-EVAL-06, REQ-DEP-04).

## 2. Configuración, seguridad base y observabilidad

- [x] 2.1 Escribir pruebas rojas para `atlas.config` (valores por defecto, variables obligatorias, rangos, resumen no sensible) y implementar configuración tipada desde entorno (REQ-DEP-01, REQ-CORE-01).
- [x] 2.2 Escribir pruebas rojas para `atlas.security.redaction` (tokens, cabeceras Bearer, claves en URLs y errores) e implementar redacción reutilizable (REQ-SEC-06, REQ-OBS-01).
- [x] 2.3 Escribir pruebas rojas para `atlas.security.path_guard` (rutas absolutas, `..`, symlinks, nombres saneados) e implementar el confinamiento y saneado de rutas (REQ-SEC-04, REQ-TOOL-04).
- [x] 2.4 Escribir pruebas rojas para `atlas.security.url_guard` (esquemas, IPs privadas/loopback/link-local/metadatos, DNS, redirecciones, puertos) e implementar la validación anti-SSRF con transporte HTTP que revalide cada redirección (REQ-SEC-02, REQ-TOOL-02).
- [x] 2.5 Escribir pruebas rojas para `atlas.observability.usage` (tokens informados, precios configurados, precios ausentes, uso ausente) e implementar la contabilidad de tokens y coste (REQ-OBS-02, REQ-CORE-06).
- [x] 2.6 Implementar logs JSON estructurados y trazas JSONL por tarea con redacción y duraciones, verificadas con pruebas unitarias (REQ-OBS-01).

## 3. Adaptador de modelos y prompts

- [x] 3.1 Escribir pruebas rojas de `atlas.models` para `hf`, `openai_compatible`, `litellm` (con monkeypatch de las clases de smolagents) y configuración incompleta; implementar la fábrica de modelos (REQ-CORE-01).
- [x] 3.2 Definir `atlas.prompts` con el prompt del agente evaluado en inglés y las plantillas de formato/validación; verificar con pruebas que el prompt contiene las reglas obligatorias y que no incluye secretos (REQ-CORE-03, REQ-SEC-01).
- [x] 3.3 Verificar con el token del operador que el modelo elegido responde y soporta tool calling/code generation; documentar el resultado en `docs/EVALUATION.md` (REQ-CORE-01, REQ-CORE-02).

## 4. Cliente de la API GAIA

- [x] 4.1 Escribir pruebas de contrato con OpenAPI 0.1.0 y respuestas simuladas para `GET /questions`, `GET /random-question`, `GET /files/{task_id}` y `POST /submit`; implementar `gaia.schemas` y `gaia.errors` (REQ-API-01, REQ-API-02, REQ-API-03).
- [x] 4.2 Escribir pruebas rojas de resiliencia (timeout, 429, 5xx, 404 sin reintento, reintentos agotados) e implementar `gaia.client` con `httpx`, streaming acotado y backoff (REQ-API-04, REQ-SEC-05).
- [x] 4.3 Implementar la construcción del envío con `username` del perfil y `agent_code` derivado de `SPACE_ID`, con pruebas para sesión ausente y `SPACE_ID` ausente (REQ-API-03, REQ-UI-06).

## 5. Herramientas de investigación y procesamiento

- [x] 5.1 Implementar `WebSearchTool` con proveedor `ddgs` por defecto y pruebas con proveedor simulado (resultados, vacío, error) (REQ-TOOL-01).
- [x] 5.2 Implementar `VisitWebpageTool` con extracción BeautifulSoup, truncado, delimitación como dato no confiable y pruebas de SSRF/redirect/tipos (REQ-TOOL-02, REQ-SEC-01, REQ-SEC-02).
- [x] 5.3 Implementar `WikipediaSearchTool` con API pública y pruebas de resultados, ausencia y error (REQ-TOOL-03).
- [x] 5.4 Implementar `DownloadTaskFileTool` vinculada al `TaskContext`, con streaming, límites, nombre saneado y pruebas de 404/403/tamaño excesivo/task_id ajeno (REQ-TOOL-04, REQ-CORE-04, REQ-SEC-04, REQ-SEC-05).
- [x] 5.5 Implementar `PdfReaderTool` con PyMuPDF y pruebas con PDF sintético, PDF corrupto/protegido y ruta fuera de workspace (REQ-TOOL-05).
- [x] 5.6 Implementar `SpreadsheetReaderTool` con pandas/openpyxl/xlrd y operaciones declarativas (selección, filtro, orden, agregación), con pruebas para XLSX, CSV, TSV y formato no soportado (REQ-TOOL-06).
- [x] 5.7 Implementar `PythonCalculatorTool` con ejecutor restringido, límites de operaciones/tiempo/salida y pruebas de importaciones prohibidas, escape y bucle infinito (REQ-TOOL-07, REQ-SEC-03).
- [x] 5.8 Implementar `ImageAnalyzerTool` con adaptador multimodal configurable y pruebas de éxito, capacidad no configurada e imagen inválida (REQ-TOOL-08).
- [x] 5.9 Implementar `AudioTranscriberTool` con backends configurables (local/API) y pruebas de éxito simulado, backend ausente y límites (REQ-TOOL-09).
- [x] 5.10 Implementar `ArchiveReaderTool` con listado/extracción confinada y pruebas de ZIP válido, ZIP Slip, symlink y zip bomb (REQ-TOOL-10, REQ-SEC-04).
- [x] 5.11 Implementar `atlas.validation` y `AnswerValidatorTool` con pruebas de formato (listas, orden, decimales, unidades, singular/plural, idioma) y de preservación de Exact Match (REQ-TOOL-11, REQ-ANS-01, REQ-ANS-02, REQ-ANS-03).
- [x] 5.12 Implementar el registro de herramientas por tarea y pruebas de que cada herramienta obligatoria está registrada con nombre, descripción y esquema de entradas válidos (REQ-CORE-02, REQ-TOOL-01..11).

## 6. Agente autónomo

- [x] 6.1 Construir `atlas.agent` con `CodeAgent`, `instructions`, herramientas ligadas al `TaskContext`, `max_steps`, `max_print_outputs_length` y `step_callbacks`; pruebas unitarias con modelo simulado que verifican la configuración (REQ-CORE-02, REQ-CORE-03, REQ-CORE-04).
- [x] 6.2 Implementar la captura de `RunResult` (respuesta, estado, pasos, tokens, duración, herramientas), el control final de higiene y el intento único de recuperación; pruebas con modelo simulado para éxito, salida sucia, límite de pasos y error de herramienta (REQ-CORE-05, REQ-CORE-06, REQ-ANS-03).
- [x] 6.3 Implementar el modo opcional `ToolCallingAgent` y la selección por configuración; prueba con modelo simulado que verifica la clase construida (REQ-CORE-02).
- [x] 6.4 Implementar el aislamiento de credenciales en el ejecutor y la opción `docker`; pruebas de que las variables sensibles no están disponibles y de fallo explícito si Docker no puede inicializarse (REQ-SEC-03, REQ-SEC-06).
- [x] 6.5 Escribir pruebas de prompt injection con páginas y archivos sintéticos maliciosos y verificar que el contenido se delimita como dato no confiable y no altera políticas ni formato (REQ-SEC-01, REQ-SEC-07).

## 7. Evaluación, persistencia y exportación

- [x] 7.1 Implementar `evaluation.store` con escritura atómica (temporal + `os.replace`) y pruebas de interrupción simulada que conservan el estado anterior (REQ-EVAL-02).
- [x] 7.2 Implementar `evaluation.runner` para las 20 preguntas con aislamiento de fallos, checkpoint tras cada pregunta, reanudación (running→pending), repetición forzada e historial de intentos; pruebas con API y agente simulados (REQ-EVAL-01, REQ-EVAL-02, REQ-EVAL-04).
- [x] 7.3 Implementar la separación estricta ejecutar/exportar/enviar con pruebas que verifican que ejecutar y exportar no llaman a `POST /submit` (REQ-EVAL-03).
- [x] 7.4 Implementar `evaluation.export` en JSON, CSV y XLSX con pruebas de 20 filas, ejecución parcial y ausencia de secretos (REQ-EVAL-05, REQ-SEC-06).
- [x] 7.5 Implementar el flujo de envío oficial que lee las 20 respuestas registradas, gestiona errores sin perder resultados y muestra la puntuación sin recalcular; pruebas con API simulada (REQ-API-03, REQ-EVAL-03, REQ-UI-06).

## 8. Interfaz Gradio y empaquetado del Space

- [x] 8.1 Implementar `app.py` con `gr.Blocks`, `gr.LoginButton`, perfil OAuth, título `ATLAS Research Agent` y estado de configuración no sensible; verificar arranque local (REQ-UI-01, REQ-UI-02, REQ-DEP-02).
- [x] 8.2 Implementar los modos de pregunta personalizada y pregunta aleatoria con métricas y sin envío; pruebas de los manejadores con agente simulado (REQ-UI-03).
- [x] 8.3 Implementar la evaluación con progreso incremental (`yield` por pregunta), reanudación y repetición forzada desde la interfaz; prueba de los generadores con runner simulado (REQ-UI-04, REQ-UI-07).
- [x] 8.4 Implementar la tabla de resultados, exportación descargable y botón de envío independiente con habilitación condicionada por login, `SPACE_ID` y estado de las tareas; pruebas de los manejadores (REQ-UI-05, REQ-UI-06).
- [x] 8.5 Configurar `demo.queue(default_concurrency_limit=1)` y verificar que dos ejecuciones simultáneas se serializan (REQ-UI-07).
- [x] 8.6 Redactar README del Space con YAML (`sdk: gradio`, `python_version: "3.12"`, `hf_oauth: true`, `hf_oauth_expiration_minutes: 480`, `app_file: app.py`) y verificar que `python app.py` arranca en local (REQ-DEP-03).
- [x] 8.7 Redactar `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/EVALUATION.md` y `docs/DEPLOYMENT.md` sincronizados con la implementación y revisar que no contienen secretos ni respuestas del benchmark (REQ-DEP-01, REQ-SEC-06, REQ-SEC-08).

## 9. Verificación final y evaluación oficial

- [x] 9.1 Ejecutar `pytest`, `ruff check` y `mypy` y corregir todos los fallos bloqueantes; registrar la evidencia en `CHANGELOG.md` o `docs/EVALUATION.md` (REQ-DEP-04).
- [x] 9.2 Ejecutar pruebas de contrato contra el esquema OpenAPI descargado (sin llamadas reales) y verificar que los modelos cubren todos los campos (REQ-API-01..03).
- [x] 9.3 Reintentar `GET /files/{task_id}` con las 5 tareas con archivo y documentar si el 404 persiste; si persiste, registrar el bloqueo externo y decidir con el usuario antes de la evaluación oficial (REQ-TOOL-04, REQ-API-02).
- [ ] 9.4 Verificar en el Space desplegado el inicio de sesión OAuth, la configuración del modelo y una pregunta sintética de extremo a extremo (REQ-UI-01, REQ-DEP-03).
- [x] 9.5 Ejecutar la evaluación completa de las 20 preguntas con el agente real, revisar la tabla de resultados y exportarla; no enviar todavía (REQ-EVAL-01, REQ-EVAL-05).
- [x] 9.6 Con autorización explícita del usuario, pulsar el envío oficial, registrar la puntuación devuelta y actualizar `docs/EVALUATION.md` con el resultado real (REQ-EVAL-03, REQ-UI-06, REQ-SEC-08). **Resultado: 70.0 % (14/20), 2026-12-15T15:05:59Z** (primer envío 60.0 % / 12/20 el 2026-12-15T12:34:17Z).
