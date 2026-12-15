# Resultados de evaluación — ATLAS Research Agent

**Idioma:** Español · [English](RESULTS.en.md)

**Estado:** ejecución local real con reintento selectivo completada; **sin envío oficial y sin puntuación oficial**. Este documento no debe interpretarse como una puntuación del curso.

## 1. Resumen ejecutivo

| Campo | Valor |
|---|---|
| Fecha de ejecución | 2026-12-14 (reintento selectivo 2026-12-15) |
| Run ID | `20261214T225316Z-bfac555c` |
| Modelo / proveedor | OpenCode Go · `deepseek-v4.1-flash` |
| Configuración | `temperature=0`, `max_steps=20` (reintento con `max_steps=30`), recuperación activada, `executor_type=local` |
| Preguntas evaluadas | 20 / 20 |
| Completadas | 12 |
| Fallidas | 8 (5 con archivo + 3 de texto) |
| Techo local (si todas las completadas fuesen correctas) | 12/20 = 60 % |
| Puntuación oficial | **No enviada / desconocida** |
| Tokens (estado final de la ejecución) | 4 005 045 entrada / 118 094 salida |
| Tokens (incluyendo todos los intentos y reintentos) | 6 126 480 entrada / 159 626 salida |
| Coste de referencia (incluyendo reintentos) | ≈ 1.01 USD (0.15/0.60 USD por Mtok; sujeto al plan Go y multiplicadores horarios) |
| Evidencias de ground truth en el estado final | 0 |
| Envío oficial realizado | No |

La puntuación mínima del curso es 30 % (6/20). El techo local de completadas es 60 % (12/20), pero **solo la API oficial puede determinar la puntuación real** y el envío está pendiente.

## 2. Resultados por pregunta

Se indexa por número de pregunta en el orden devuelto por `GET /questions`; no se incluyen identificadores de tareas ni respuestas concretas para respetar la integridad académica.

| # | ¿Archivo? | Estado | Duración (s) | Tokens in / out | Motivo |
|---|---|---|---|---|---|
| 1 | No | Completada | 95.9 | 277 354 / 4 114 | OK (reintento con 30 pasos) |
| 2 | No | Fallida | 286.0 | 556 261 / 13 447 | Límite de pasos (vídeo de YouTube; reintento fallido) |
| 3 | No | Completada | 1.8 | 3 755 / 135 | OK |
| 4 | Sí | Fallida | 194.8 | 187 605 / 7 217 | Límite de pasos (archivo no descargable: 404) |
| 5 | No | Completada | 115.6 | 157 112 / 3 608 | OK (reintento con 30 pasos) |
| 6 | No | Completada | 7.0 | 3 853 / 723 | OK |
| 7 | No | Completada | 41.3 | 27 342 / 1 048 | OK |
| 8 | No | Fallida | 275.7 | 817 582 / 18 169 | Límite de pasos (LibreTexts; reintento fallido) |
| 9 | No | Completada | 121.9 | 25 977 / 8 666 | OK |
| 10 | Sí | Fallida | 178.9 | 194 196 / 7 995 | Límite de pasos (archivo no descargable: 404) |
| 11 | No | Completada | 116.3 | 121 130 / 2 991 | OK |
| 12 | Sí | Fallida | 184.4 | 180 340 / 5 982 | Límite de pasos (archivo no descargable: 404) |
| 13 | No | Completada | 19.7 | 29 409 / 584 | OK |
| 14 | Sí | Fallida | 97.6 | 156 447 / 4 124 | Límite de pasos (archivo no descargable: 404) |
| 15 | No | Fallida | 155.2 | 409 957 / 6 797 | Límite de pasos (artículo/papel NASA; reintento fallido) |
| 16 | No | Completada | 175.1 | 298 041 / 12 519 | OK (reintento con 30 pasos y lectura de PDF remoto) |
| 17 | No | Completada | 50.0 | 64 359 / 1 722 | OK |
| 18 | No | Completada | 122.4 | 116 550 / 4 713 | OK |
| 19 | Sí | Fallida | 107.5 | 177 580 / 7 547 | Límite de pasos (archivo no descargable: 404) |
| 20 | No | Completada | 97.9 | 200 195 / 5 993 | OK |

## 3. Reintento selectivo y mejoras aplicadas (2026-12-15)

Se reintentaron solo las 6 tareas de texto fallidas con `max_steps=30` y con soporte nuevo para extraer texto de PDF remotos desde `visit_webpage`:

- **Recuperadas (3):** preguntas 1, 5 y 16 pasaron a `completed`.
- **Seguían fallando (3):**
  - Pregunta 2 (vídeo de YouTube): el reintento con `max_steps=30` volvió a fallar por límite de pasos y errores de parseo de llamadas DSML del modelo; se descartó el intento anterior porque en los resultados de búsqueda aparecía una URL de dataset de respuestas (filtrada ahora por la política de integridad, sin que llegara a abrirse).
  - Pregunta 8 (LibreTexts): 32 pasos y ~818k tokens de entrada sin respuesta final; el sitio devuelve 403/bloqueos.
  - Pregunta 15 (artículo Universe Today → paper → agencia NASA): 32 pasos sin respuesta final.
- **Filtro de integridad en resultados de búsqueda:** `web_search` descarta ahora resultados cuya URL apunte a repositorios/datasets de respuestas o que contengan el `task_id` en título, URL o fragmento, además de bloquear consultas y visitas prohibidas.

No se recomienda seguir reintentando estas 3 tareas sin un cambio de enfoque (por ejemplo, transcripción de YouTube o un modelo más capable), dado el consumo de tokens observado.

## 4. Tareas con archivo (5/5 fallidas) y opción de recuperación

`GET /files/{task_id}` sigue devolviendo HTTP 404 para las 5 tareas con archivo (`.mp3` ×2, `.png`, `.py`, `.xlsx`). Se intentó obtener los archivos de entrada desde el dataset oficial `gaia-benchmark/GAIA` (`2023/validation/<file_name>`), pero Hugging Face respondió **403**: el dataset es `gated` y la cuenta debe aceptar las condiciones de acceso en https://huggingface.co/datasets/gaia-benchmark/GAIA. No se ha accedido a parquet, metadatos ni ground truth.

Preparación ya existente: si el usuario acepta el acceso al dataset y descarga los 5 archivos de entrada (solo los archivos, nunca respuestas) en `ATLAS_LOCAL_TASK_FILES_DIR` con el formato `<task_id>__<file_name>`, `download_task_file` los usa como fallback y las 5 tareas pueden relanzarse con `force_task_ids`. Con ellas el techo potencial sería 17/20 = 85 % si el resto se mantuviera.

## 5. Integridad académica

- Todas las ejecuciones finales se realizaron con `atlas.security.integrity` activo y el prompt reforzado.
- El estado final no contiene URLs de ground truth/repositorios de soluciones en las evidencias (0 coincidencias). El intento previo de la pregunta 2 mostraba una URL de ese tipo solo en un resultado de búsqueda, sin abrirla; se descartó y se repitió con el filtro de resultados activo.
- Las ejecuciones `20261214T220915Z-384c6d3f` y `20261214T223303Z-aa7d4625` se descartaron (bug de `is_initialized` e intentos de búsqueda de respuestas antes del control de integridad).
- No se ha consultado el dataset GAIA con respuestas ni repositorios de soluciones.

## 6. Artefactos y reproducibilidad

- Directorio de la ejecución: `.atlas/runs/20261214T225316Z-bfac555c/` (ignorado por Git; no se sube al repositorio).
- Exportaciones más recientes: `exports/results_20261215T002948Z.{json,csv,xlsx}`.
- Pruebas automatizadas: **145 pruebas en verde** (`pytest`), `ruff check` y `mypy` sin errores, sin consumir la API oficial ni proveedores externos.
- Para reproducir: configurar `.env` (ver `README.es.md`), ejecutar la evaluación desde Gradio o con el runner, revisar la tabla y exportar.

## 7. Limitaciones y siguientes pasos

1. **Envío oficial bloqueado:** sin un Space público de Hugging Face (`SPACE_ID`), el envío permanece deshabilitado. Hugging Face devolvió HTTP 402 al crear un Space Gradio `cpu-basic` sin suscripción PRO. El código público está en GitHub.
2. **Archivos 404 + dataset gated:** aceptar las condiciones de `gaia-benchmark/GAIA` y colocar los 5 archivos de entrada en el buzón local permitiría relanzar esas tareas.
3. **Preguntas 2, 8 y 15:** fallidas tras reintento; no se recomienda insistir sin cambiar de enfoque.
4. **Puntuación oficial:** no existe todavía; no debe publicarse ni inferirse una puntuación distinta de la que devuelva la API tras un envío real.
