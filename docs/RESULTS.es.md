# Resultados de evaluación — ATLAS Research Agent

**Idioma:** Español · [English](RESULTS.en.md)

**Estado:** ejecución local real completada; **sin envío oficial y sin puntuación oficial**. Este documento no debe interpretarse como una puntuación del curso.

## 1. Resumen ejecutivo

| Campo | Valor |
|---|---|
| Fecha de ejecución | 2026-12-14 |
| Run ID | `20261214T225316Z-bfac555c` |
| Modelo / proveedor | OpenCode Go · `deepseek-v4.1-flash` |
| Configuración | `temperature=0`, `max_steps=20`, recuperación activada, `executor_type=local` |
| Preguntas evaluadas | 20 / 20 |
| Completadas | 9 |
| Fallidas | 11 |
| Techo local (si todas las completadas fuesen correctas) | 9/20 = 45 % |
| Puntuación oficial | **No enviada / desconocida** |
| Tokens de entrada | 3 344 792 |
| Tokens de salida | 96 475 |
| Coste de referencia | ≈ 0.56 USD (tarifa 0.15/0.60 USD por Mtok; sujeto al plan Go y multiplicadores horarios) |
| Duración aproximada | ≈ 35 minutos |
| Evidencias de ground truth detectadas | 0 |
| Envío oficial realizado | No |

La puntuación mínima del curso es 30 % (6/20). Si al menos 6 de las 9 respuestas completadas fuesen correctas, se superaría el umbral, pero **solo la API oficial puede determinarlo** y el envío está pendiente.

## 2. Resultados por pregunta

Se indexa por número de pregunta en el orden devuelto por `GET /questions`; no se incluyen identificadores de tareas ni respuestas concretas para respetar la integridad académica.

| # | ¿Archivo? | Estado | Duración (s) | Tokens in / out | Motivo |
|---|---|---|---|---|---|
| 1 | No | Fallida | 97.7 | 232 967 / 6 355 | Límite de pasos (`max_steps`) |
| 2 | No | Fallida | 130.9 | 280 729 / 7 240 | Límite de pasos (`max_steps`) |
| 3 | No | Completada | 1.8 | 3 755 / 135 | OK |
| 4 | Sí | Fallida | 194.8 | 187 605 / 7 217 | Límite de pasos (archivo no descargable: 404) |
| 5 | No | Fallida | 121.5 | 196 775 / 5 659 | Límite de pasos (`max_steps`) |
| 6 | No | Completada | 7.0 | 3 853 / 723 | OK |
| 7 | No | Completada | 41.3 | 27 342 / 1 048 | OK |
| 8 | No | Fallida | 135.0 | 402 817 / 5 826 | Límite de pasos (`max_steps`) |
| 9 | No | Completada | 121.9 | 25 977 / 8 666 | OK |
| 10 | Sí | Fallida | 178.9 | 194 196 / 7 995 | Límite de pasos (archivo no descargable: 404) |
| 11 | No | Completada | 116.3 | 121 130 / 2 991 | OK |
| 12 | Sí | Fallida | 184.4 | 180 340 / 5 982 | Límite de pasos (archivo no descargable: 404) |
| 13 | No | Completada | 19.7 | 29 409 / 584 | OK |
| 14 | Sí | Fallida | 97.6 | 156 447 / 4 124 | Límite de pasos (archivo no descargable: 404) |
| 15 | No | Fallida | 106.3 | 365 918 / 3 507 | Límite de pasos (`max_steps`) |
| 16 | No | Fallida | 175.2 | 376 848 / 8 448 | Límite de pasos (`max_steps`) |
| 17 | No | Completada | 50.0 | 64 359 / 1 722 | OK |
| 18 | No | Completada | 122.4 | 116 550 / 4 713 | OK |
| 19 | Sí | Fallida | 107.5 | 177 580 / 7 547 | Límite de pasos (archivo no descargable: 404) |
| 20 | No | Completada | 97.9 | 200 195 / 5 993 | OK |

## 3. Análisis de fallos

### Tareas con archivo (5/5 fallidas)

En el momento de la ejecución, `GET /files/{task_id}` devolvía HTTP 404 (`No file path associated with task_id ...`) para las 5 tareas que declaran `file_name` (extensiones `.mp3` ×2, `.png`, `.py`, `.xlsx`). El agente intentó resolverlas sin el archivo y agotó el presupuesto de pasos. El código público del Space de puntuación sugiere que el mapeo `task_file_paths` solo se rellena si `file_path` del dataset existe como archivo en el contenedor; no se ha accedido a ground truth para confirmarlo.

Mitigaciones disponibles: corrección del endpoint por los mantenedores, reintento diferido o buzón local opcional `ATLAS_LOCAL_TASK_FILES_DIR` con archivos de entrada de procedencia legítima (nunca respuestas).

### Tareas de texto que agotan pasos (6/20)

Las preguntas 1, 2, 5, 8, 15 y 16 consumieron los 20 pasos sin emitir respuesta final. Entre las causas observadas en trazas: varias fuentes web requieren múltiples consultas y visitas, algunas páginas bloquean o limitan la extracción, y el modelo intercala ocasionalmente llamadas con sintaxis que `CodeAgent` no puede parsear (`Error in code parsing`), consumiendo un paso. Aumentar `max_steps` o cambiar a `ToolCallingAgent`/ajustar el prompt podría recuperar algunas, pero no se ha ejecutado una nueva optimización.

## 4. Integridad académica

- La ejecución final se realizó con el control `atlas.security.integrity` activo y el prompt reforzado.
- Se revisaron las evidencias de las 20 tareas: **0 URLs** de repositorios de respuestas, `expected_answer`, `ground_truth`, `questions_data`, `owl-sft`, `gaia-benchmark/GAIA` o similares.
- Las ejecuciones `20261214T220915Z-384c6d3f` y `20261214T223303Z-aa7d4625` se descartaron: la primera por un bug de inicialización de herramientas (`is_initialized`) y la segunda porque el agente intentó buscar el `task_id` y posibles fuentes de respuestas antes de implantar el control de integridad. No se usan para la puntuación ni se envían.
- No se ha consultado el dataset GAIA con respuestas ni repositorios de soluciones.

## 5. Artefactos y reproducibilidad

- Directorio de la ejecución: `.atlas/runs/20261214T225316Z-bfac555c/` (ignorado por Git; no se sube al repositorio).
- Exportaciones generadas: `exports/results_20261214T232828Z.{json,csv,xlsx}`.
- Script de ejecución local: equivalente a `python -c` usando `atlas.config.load_settings`, `atlas.evaluation.EvaluationRunner` y `atlas.gaia.GaiaClient`, cargando `.env` con `ATLAS_API_KEY` y, opcionalmente, `HF_TOKEN`.
- Pruebas automatizadas: **144 pruebas en verde** (`pytest`), `ruff check` y `mypy` sin errores, sin consumir la API oficial ni proveedores externos.
- Para reproducir: configurar `.env` (ver `README.es.md`), ejecutar la evaluación desde la interfaz Gradio o con el runner, revisar la tabla y exportar.

## 6. Limitaciones y siguientes pasos

1. **Envío oficial bloqueado:** sin un Space público de Hugging Face (`SPACE_ID`), el envío permanece deshabilitado. Hugging Face devolvió HTTP 402 al crear un Space Gradio `cpu-basic` sin suscripción PRO. Mientras tanto el código público está en GitHub.
2. **Endpoint de archivos 404:** limita el techo actual al 75 % (15 tareas sin archivo) y en esta ejecución las 5 tareas con archivo fallaron.
3. **Límite de pasos en 6 tareas de texto:** posible mejora futura.
4. **Puntuación oficial:** no existe todavía; no debe publicarse ni inferirse una puntuación distinta de la que devuelva la API tras un envío real.
