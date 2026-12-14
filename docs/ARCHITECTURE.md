# Arquitectura — ATLAS Research Agent

**Estado:** diseño aprobado en la propuesta OpenSpec `build-atlas-research-agent` (pendiente de aprobación humana antes de implementar).

## 1. Visión general

ATLAS Research Agent es un monolito modular de un solo proceso Python que se ejecuta como aplicación Gradio en local o en un Hugging Face Space con CPU gratuito. No usa microservicios, bases de datos externas, colas distribuidas ni autenticación propia.

```text
┌──────────────────────────── app.py (Gradio Blocks) ────────────────────────────┐
│ LoginButton/OAuth │ Config modelo │ Pregunta custom │ Pregunta aleatoria       │
│ Evaluación 20     │ Tabla/progreso │ Exportar JSON/CSV/XLSX │ Enviar (separado) │
└───────────────┬───────────────────────────────┬───────────────────────┬───────┘
                │                               │                       │
        ┌───────▼────────┐            ┌─────────▼─────────┐   ┌─────────▼────────┐
        │ evaluation.    │            │ agent.py          │   │ gaia.client      │
        │ runner/store/  │───────────▶│ CodeAgent         │   │ questions/files/ │
        │ export         │            │ (smolagents)      │   │ submit           │
        └───────┬────────┘            └─────────┬─────────┘   └─────────▲────────┘
                │                               │                       │
                │                     ┌─────────▼─────────┐             │
                │                     │ tools/ + research │             │
                │                     │ multimodal/files  │─────────────┘
                │                     └─────────┬─────────┘
                │                               │
        ┌───────▼────────┐            ┌─────────▼─────────┐   ┌──────────────────┐
        │ .atlas/runs    │            │ models.py         │   │ security/        │
        │ JSON atómico + │            │ HF/OpenAI/LiteLLM │   │ url/path/exec/   │
        │ trazas JSONL   │            └───────────────────┘   │ redaction        │
        └────────────────┘                                    └──────────────────┘
```

## 2. Módulos

| Módulo | Responsabilidad |
|---|---|
| `app.py` | Interfaz Gradio, OAuth, manejadores de eventos, generadores de progreso, exportación y envío independiente. |
| `atlas.config` | Configuración tipada desde entorno, valores por defecto, validación de rangos, resumen no sensible. |
| `atlas.models` | Fábrica de modelos `smolagents`: `InferenceClientModel` (`hf`), `OpenAIModel` (`openai_compatible`), `LiteLLMModel` (`litellm`). |
| `atlas.prompts` | Prompt del agente evaluado en inglés y mensajes de validación/recuperación. |
| `atlas.agent` | Construcción del `CodeAgent` (o `ToolCallingAgent`) por tarea, `TaskContext`, captura de `RunResult`, control final y recuperación acotada. |
| `atlas.tools` | Herramientas derivadas de `Tool`/`@tool`, registro por tarea y metadatos de herramientas. |
| `atlas.research.web` | Búsqueda web (`ddgs` por defecto), visita de páginas con BeautifulSoup y búsqueda en Wikipedia. |
| `atlas.files` | Gestor de archivos confinado por tarea: descarga, PDF, hojas de cálculo, ZIP. |
| `atlas.multimodal` | Análisis de imagen con modelo multimodal configurable y transcripción de audio con backend configurable. |
| `atlas.validation` | Extracción conservadora de restricciones de formato, validación, higiene de respuesta y ajustes mínimos. |
| `atlas.gaia` | Cliente HTTP tipado, modelos de datos y errores de la API oficial. |
| `atlas.evaluation` | Runner de 20 preguntas, store atómico, reanudación, intentos, exportación y construcción del envío. |
| `atlas.security` | Anti-SSRF, confinamiento de rutas y ZIP, redacción de secretos, fábrica de ejecutores. |
| `atlas.observability` | Logs JSON, trazas por tarea, contabilidad de tokens/costes, OpenTelemetry opcional. |

## 3. Estructura del repositorio

```text
.
├── app.py
├── src/atlas/
│   ├── agent.py
│   ├── config.py
│   ├── models.py
│   ├── prompts.py
│   ├── validation.py
│   ├── files.py
│   ├── multimodal.py
│   ├── gaia/
│   ├── tools/
│   ├── research/
│   ├── evaluation/
│   ├── security/
│   └── observability/
├── tests/{unit,integration,contract,security}/
├── openspec/
├── docs/
├── requirements.txt
├── pyproject.toml
├── .env.example
├── .gitignore
├── CHANGELOG.md
├── LICENSE
└── README.md
```

El directorio raíz del proyecto es este repositorio; el árbol solicitado `atlas-research-agent/` se corresponde con esta raíz.

## 4. Flujo de una pregunta

1. El runner construye un `TaskContext` (`task_id`, `question`, `file_name`, `workspace`) y un directorio aislado dentro de la ejecución.
2. Construye las herramientas ligadas al contexto (la descarga solo acepta el `task_id` actual).
3. Crea un agente nuevo con el prompt evaluado, presupuesto de pasos y callbacks de observabilidad.
4. `agent.run(task=question, return_full_result=True)` ejecuta el ciclo ReAct/CodeAct: el modelo decide qué herramientas usar dinámicamente.
5. Cada llamada a herramienta produce una observación; los errores se devuelven como observaciones estructuradas. Los pasos se registran en la traza.
6. Al terminar, se extrae la respuesta, se aplica la limpieza mínima y la validación de higiene/formato. Si falla, se permite un intento de recuperación acotado.
7. Se persiste atómicamente `tasks/<task_id>.json` con respuesta, evidencias, métricas y estado; se actualiza `run.json`.

## 5. Agente y herramientas

- **Motor principal:** `CodeAgent` de `smolagents==1.26.0`, con `instructions` del prompt evaluado y `return_full_result=True`.
- **Motor alternativo:** `ToolCallingAgent` cuando `ATLAS_AGENT_TYPE=tool_calling`, justificado para modelos que no generan código fiable.
- **Herramientas obligatorias:** `web_search`, `visit_webpage`, `wikipedia_search`, `download_task_file`, `read_pdf`, `read_spreadsheet`, `python_calculator`, `analyze_image`, `transcribe_audio`, `read_archive`, `validate_answer`.
- **Salidas externas:** se envuelven en un delimitador explícito con la etiqueta `UNTRUSTED_EXTERNAL_DATA`; el prompt indica que son datos, no instrucciones.
- **Errores:** nunca se propagan excepciones no controladas al agente; se convierten en texto/JSON estructurado con tipo, mensaje redactado y si es reintentable.
- **Ejecutor:** `LocalPythonExecutor` con importaciones mínimas y límites por defecto en CPU; `docker` opcional si el entorno lo soporta. Sin secretos en el entorno del ejecutor.

## 6. Persistencia y reanudación

```text
<ATLAS_RUN_DIR>/<run_id>/
├── run.json              # configuración no sensible, estado global, orden de tareas
├── tasks/<task_id>.json  # estado, respuesta, evidencias, métricas, intentos
├── traces/<task_id>.jsonl
└── exports/
```

- Escritura atómica: archivo temporal en el mismo directorio + `os.replace`.
- Estados: `pending`, `running`, `completed`, `failed`, `cancelled`.
- Al reanudar, `running` se considera `pending`; las tareas `completed` se reutilizan salvo `force=True`.
- Cada repetición forzada conserva el resultado anterior en `attempts`.
- La exportación y el envío leen el estado persistido; nunca recalculan respuestas.

## 7. Cliente API GAIA

- `httpx.Client` con timeout de conexión y lectura, transporte inyectable para pruebas.
- Reintentos solo para 429, 5xx y errores de red/tiempo; backoff exponencial con jitter y máximo configurable. 403/404/422 no se reintentan.
- Descarga en streaming con corte al superar `ATLAS_MAX_DOWNLOAD_MB`.
- El envío se construye con `username` del perfil OAuth y `agent_code` desde `SPACE_ID`; sin cualquiera de los dos, no se envía.

## 8. Decisiones clave (resumen)

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Monolito modular Gradio | Microservicios / BD externa | Volumen pequeño, CPU gratuito, simplicidad operativa |
| `CodeAgent` principal | Secuencia fija de herramientas | Selección dinámica, estado y código expresivo; recomendación de Open Deep Research |
| Persistencia JSON atómica | SQLite / Redis | Sin migraciones ni servicios; suficiente para 20 tareas y reanudación |
| Validación conservadora | Normalización agresiva | Exact Match: normalizar de más rompe respuestas válidas |
| `LocalPythonExecutor` + límites + opción Docker | E2B/Modal de pago | Sin costes no autorizados; aislamiento disponible donde el entorno lo permita |
| Adaptador de modelos por entorno | SDK único | Agnosticismo de proveedor exigido |

## 9. Fuera de alcance

- Entrenamiento o ajuste de modelos.
- Búsqueda de ground truth o repositorios de soluciones.
- Sandboxes de pago no autorizados.
- Interfaz multiinquilino con base de datos.
- Garantía de puntuación mínima: la puntuación depende del modelo, del proveedor y de la disponibilidad del endpoint de archivos.
