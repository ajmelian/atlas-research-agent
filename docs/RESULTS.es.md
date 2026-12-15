# Resultados de evaluación — ATLAS Research Agent

**Idioma:** Español · [English](RESULTS.en.md)

**Estado:** evaluación completada y **envío oficial realizado**. Puntuación oficial de la API: **60.0 % (12/20 aciertos)**. El techo local de completadas era 80 % (16/20); las 4 tareas fallidas se enviaron vacías.

## 1. Resumen ejecutivo

| Campo | Valor |
|---|---|
| Fecha de ejecución | 2026-12-14 · reintentos selectivos 2026-12-15 |
| Run ID | `20261214T225316Z-bfac555c` |
| Modelo / proveedor | OpenCode Go · `deepseek-v4.1-flash` |
| Configuración | `temperature=0`, `CodeAgent`, `max_steps=20` (reintentos con `max_steps=30`), `executor_type=local`, audio local `faster-whisper:base` |
| Preguntas evaluadas | 20 / 20 |
| Completadas | **16** |
| Fallidas | **4** (1 con archivo + 3 de texto) |
| Techo local (si todas las completadas fuesen correctas) | **16/20 = 80 %** |
| Puntuación oficial | **60.0 % — 12/20 aciertos** (API oficial, 2026-12-15T12:34:17Z) |
| Tokens registrados (estado final de la última tentativa) | 3 253 213 entrada / 92 273 salida (la tentativa agotada por tiempo de la pregunta 4 no informó tokens) |
| Tokens registrados (todos los intentos con datos) | 6 270 816 entrada / 166 670 salida |
| Coste de referencia (todos los intentos) | ≈ 1.04 USD (0.15/0.60 USD por Mtok; sujeto al plan Go y multiplicadores horarios) |
| Evidencias de ground truth en el estado final | 0 |
| Envío oficial realizado | **Sí** — usuario `ajmelper`, `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main` |

La puntuación mínima del curso es 30 % (6/20). La **puntuación oficial es 60.0 % (12/20)**, por lo que se supera el mínimo y se alcanza el objetivo técnico del 60 %; no se alcanzó la aspiración del 80 %. El techo local de completadas era 80 % (16/20), lo que indica que 12 de las 16 respuestas completadas coincidieron exactamente con la respuesta esperada por la API.

## 2. Resultados por pregunta

Se indexa por número de pregunta en el orden devuelto por `GET /questions`; no se incluyen identificadores de tareas ni respuestas concretas para respetar la integridad académica.

| # | ¿Archivo? | Estado | Duración (s) | Tokens in / out | Motivo |
|---|---|---|---|---|---|
| 1 | No | Completada | 95.9 | 277 354 / 4 114 | OK (reintento con 30 pasos) |
| 2 | No | Fallida | 286.0 | 556 261 / 13 447 | Límite de pasos (vídeo de YouTube; reintento fallido) |
| 3 | No | Completada | 1.8 | 3 755 / 135 | OK |
| 4 | Sí | Fallida | 703.6 | no disponible / no disponible | Tiempo máximo agotado (700 s) resolviendo puzzle de ajedrez a partir de la imagen |
| 5 | No | Completada | 115.6 | 157 112 / 3 608 | OK (reintento con 30 pasos) |
| 6 | No | Completada | 7.0 | 3 853 / 723 | OK |
| 7 | No | Completada | 41.3 | 27 342 / 1 048 | OK |
| 8 | No | Fallida | 275.7 | 817 582 / 18 169 | Límite de pasos (LibreTexts; reintento fallido) |
| 9 | No | Completada | 121.9 | 25 977 / 8 666 | OK |
| 10 | Sí | Completada | 34.8 | 40 057 / 1 824 | OK (audio, `faster-whisper:base`) |
| 11 | No | Completada | 116.3 | 121 130 / 2 991 | OK |
| 12 | Sí | Completada | 26.0 | 34 079 / 1 769 | OK (archivo `.py` leído como texto inerte) |
| 13 | No | Completada | 19.7 | 29 409 / 584 | OK |
| 14 | Sí | Completada | 16.9 | 17 304 / 657 | OK (audio, `faster-whisper:base`) |
| 15 | No | Fallida | 155.2 | 409 957 / 6 797 | Límite de pasos (artículo/papel NASA; reintento fallido) |
| 16 | No | Completada | 175.1 | 298 041 / 12 519 | OK (reintento con 30 pasos y PDF remoto) |
| 17 | No | Completada | 50.0 | 64 359 / 1 722 | OK |
| 18 | No | Completada | 122.4 | 116 550 / 4 713 | OK |
| 19 | Sí | Completada | 36.7 | 52 896 / 2 794 | OK (hoja de cálculo XLSX) |
| 20 | No | Completada | 97.9 | 200 195 / 5 993 | OK |

## 3. Cronología de reintentos y mejoras

### 2026-12-15 — Reintento de las 6 tareas de texto fallidas

- `max_steps=30` solo sobre las 6 tareas de texto fallidas, con extracción de texto de PDF remotos en `visit_webpage` y filtro de resultados de búsqueda en `web_search`.
- Recuperadas 3 (preguntas 1, 5 y 16). Seguían fallando 2 (vídeo de YouTube), 8 (LibreTexts) y 15 (paper NASA).
- El intento previo de la pregunta 2 se descartó porque un resultado de búsqueda mostraba una URL de dataset de respuestas (nunca se abrió); se repitió con el filtro activo y falló por límite de pasos.

### 2026-12-15 — Archivos de entrada oficiales y reintento de las 5 tareas con archivo

- El usuario aceptó las condiciones del dataset oficial `gaia-benchmark/GAIA`. Se descargaron **solo los 5 archivos de entrada** de `2023/validation/<file_name>` al buzón local `.atlas/task_files/` (ignorado por Git): 1 PNG, 2 MP3, 1 `.py` y 1 XLSX. No se descargaron parquet, metadatos ni ground truth.
- El backend de audio por API de Hugging Face devolvió **HTTP 402** (`Purchase pre-paid credits... or subscribe to PRO`). Se implementó y activó un backend local gratuito por defecto: `faster-whisper` (modelo `base`, CPU, `int8`) con decodificación vía `ffmpeg`/`imageio-ffmpeg`. La API OpenAI-compatible sigue disponible como opción configurable.
- Reintento de las 5 tareas con `max_steps=30`, `max_question_time_s=700` y buzón local: **4 completadas** (preguntas 10, 12, 14 y 19) y **1 fallida** (pregunta 4, imagen de puzzle de ajedrez: el agente extrajo el tablero pero agotó 700 s intentando resolverlo con código; tercera tentativa).
- Las tareas `.py` se resolvieron leyendo el archivo como texto inerte, sin ejecutarlo.

## 4. Fallos restantes (4/20)

1. **Pregunta 2 — vídeo de YouTube:** el contenido del vídeo no es accesible como texto mediante las herramientas actuales; el reintento con 30 pasos falló por límite de pasos y errores de parseo DSML del modelo. Un enfoque futuro sería transcripción de YouTube o un modelo multimodal de vídeo.
2. **Pregunta 4 — imagen (puzzle de ajedrez):** el archivo PNG se descargó y el modelo analizó la imagen, pero el agente consumió 700 s y 23 pasos escribiendo un solver de ajedrez sin llegar a una respuesta final. Un enfoque futuro sería un prompt más directo o un modelo con mejor razonamiento visual.
3. **Pregunta 8 — LibreTexts:** 32 pasos y ~818k tokens sin respuesta final; el sitio devuelve 403/bloqueos.
4. **Pregunta 15 — artículo Universe Today → paper → agencia NASA:** 32 pasos sin respuesta final.

No se recomienda seguir reintentando estas 4 tareas con el mismo enfoque dado el consumo de tokens observado.

## 5. Integridad académica

- Todas las ejecuciones finales se realizaron con `atlas.security.integrity` activo y el prompt reforzado.
- El estado final no contiene URLs de ground truth/repositorios de soluciones en las evidencias (0 coincidencias).
- Las ejecuciones `20261214T220915Z-384c6d3f` y `20261214T223303Z-aa7d4625` se descartaron (bug de `is_initialized` e intentos de búsqueda de respuestas antes del control de integridad).
- Los archivos de entrada usados son solo los adjuntos oficiales de la tarea; no se consultó el dataset con respuestas ni repositorios de soluciones.

## 6. Artefactos y reproducibilidad

- Directorio de la ejecución: `.atlas/runs/20261214T225316Z-bfac555c/` (ignorado por Git; no se sube al repositorio).
- Buzón local de entrada: `.atlas/task_files/` (ignorado por Git; no se sube al repositorio).
- Exportaciones más recientes: `exports/results_20261215T113153Z.{json,csv,xlsx}`.
- Pruebas automatizadas: **146 pruebas en verde** (`pytest`), `ruff check` y `mypy` sin errores, sin consumir la API oficial ni proveedores externos.
- Para reproducir: configurar `.env` (ver `README.es.md`), ejecutar la evaluación desde Gradio o con el runner, revisar la tabla y exportar.

## 7. Limitaciones y siguientes pasos

1. **Resultado oficial:** **60.0 % (12/20)** según la API oficial; el mensaje devuelto fue `Score calculated successfully: 12/20 total questions answered correctly (20 valid tasks attempted). High score updated on leaderboard.` El Space público está desplegado en hardware gratuito `zero-a10g` y sirve como `agent_code`.
2. **Margen de mejora:** las 4 tareas fallidas (preguntas 2, 4, 8 y 15) se enviaron con respuesta vacía; mejorar esos casos podría acercarse al techo local del 80 %.
