# Resultados de evaluación — ATLAS Research Agent

**Idioma:** Español · [English](RESULTS.en.md)

**Estado:** evaluación completada y **envío oficial realizado**. Puntuación oficial de la API: **70.0 % (14/20 aciertos)**, con **18/20 tareas completadas** (techo local 90 %). Las 2 tareas fallidas (preguntas 4 y 15) se enviaron vacías.

## 1. Resumen ejecutivo

| Campo | Valor |
|---|---|
| Fecha de ejecución | 2026-12-14 · reintentos selectivos 2026-12-15 |
| Run ID | `20261214T225316Z-bfac555c` |
| Modelos | OpenCode Go · `deepseek-v4.1-flash` (principal) y `qwen3.8-flash` (reintentos de texto, visión y vídeo) |
| Configuración | `temperature=0`, `CodeAgent`, `max_steps=20`–`35` según intento, audio local `faster-whisper:base`, `ATLAS_CODE_TIMEOUT_S=180` |
| Preguntas evaluadas | 20 / 20 |
| Completadas | **18** |
| Fallidas | **2** (preguntas 4 y 15) |
| Techo local (si todas las completadas fuesen correctas) | **18/20 = 90 %** |
| Puntuación oficial | **70.0 % — 14/20 aciertos** (API oficial, 2026-12-15T15:05:59Z) |
| Envío oficial realizado | **Sí** — usuario `ajmelper`, `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main` |
| Tokens registrados (estado final de las últimas tentativas) | 2 359 757 entrada / 75 167 salida |
| Tokens registrados (todos los intentos con datos) | 10 525 471 entrada / 252 462 salida |
| Coste de referencia (todos los intentos) | ≈ 1.73 USD (0.15/0.60 USD por Mtok; sujeto al plan Go y multiplicadores horarios) |
| Evidencias de ground truth en el estado final | 0 |

La puntuación mínima del curso es 30 % (6/20). La **puntuación oficial es 70.0 % (14/20)**, por encima del mínimo y del objetivo técnico del 60 %; no se alcanzó la aspiración del 80 %. De las 18 respuestas completadas, 14 coincidieron exactamente con la respuesta esperada por la API.

## 2. Resultados por pregunta

Se indexa por número de pregunta en el orden devuelto por `GET /questions`; no se incluyen identificadores de tareas ni respuestas concretas para respetar la integridad académica.

| # | ¿Archivo? | Estado | Duración (s) | Tokens in / out | Notas |
|---|---|---|---|---|---|
| 1 | No | Completada | 95.9 | 277 354 / 4 114 | OK (reintento con 30 pasos) |
| 2 | No | Completada | 285.6 | 101 874 / 4 017 | OK (herramienta `analyze_video`, modelo `qwen3.8-flash`) |
| 3 | No | Completada | 1.8 | 3 755 / 135 | OK |
| 4 | Sí | Fallida | 626.0 | no disponible / no disponible | Imagen de ajedrez; timeout en la tentativa final |
| 5 | No | Completada | 115.6 | 157 112 / 3 608 | OK (reintento con 30 pasos) |
| 6 | No | Completada | 7.0 | 3 853 / 723 | OK |
| 7 | No | Completada | 41.3 | 27 342 / 1 048 | OK |
| 8 | No | Completada | 250.8 | 385 682 / 8 951 | OK (cabeceras de navegador para LibreTexts) |
| 9 | No | Completada | 121.9 | 25 977 / 8 666 | OK |
| 10 | Sí | Completada | 34.8 | 40 057 / 1 824 | OK (audio, `faster-whisper:base`) |
| 11 | No | Completada | 116.3 | 121 130 / 2 991 | OK |
| 12 | Sí | Completada | 26.0 | 34 079 / 1 769 | OK (`.py` leído como texto inerte) |
| 13 | No | Completada | 19.7 | 29 409 / 584 | OK |
| 14 | Sí | Completada | 16.9 | 17 304 / 657 | OK (audio, `faster-whisper:base`) |
| 15 | No | Fallida | 176.5 | 402 788 / 8 339 | Paper NASA; agotó pasos en la tentativa final |
| 16 | No | Completada | 175.1 | 298 041 / 12 519 | OK (reintento con 30 pasos y PDF remoto) |
| 17 | No | Completada | 50.0 | 64 359 / 1 722 | OK |
| 18 | No | Completada | 122.4 | 116 550 / 4 713 | OK |
| 19 | Sí | Completada | 36.7 | 52 896 / 2 794 | OK (hoja de cálculo XLSX) |
| 20 | No | Completada | 97.9 | 200 195 / 5 993 | OK |

## 3. Historial de envíos oficiales

| Fecha (UTC) | Estado local | Puntuación oficial | Aciertos |
|---|---|---|---|
| 2026-12-15T12:34:17Z | 16 completadas / 4 vacías | **60.0 %** | 12/20 |
| 2026-12-15T15:05:59Z | 18 completadas / 2 vacías | **70.0 %** | 14/20 |

El segundo envío mantenía las 16 respuestas anteriores y sustituyó las preguntas 2 y 8 (antes vacías) por respuestas nuevas obtenidas con el agente mejorado; ambas coincidieron con la respuesta esperada (+2 aciertos). El mensaje de la API fue `Score calculated successfully: 14/20 total questions answered correctly (20 valid tasks attempted). High score updated on leaderboard.`

## 4. Mejoras de la tercera iteración (2026-12-15)

- `visit_webpage`: cabeceras de navegador reales (`User-Agent`, `Accept`, `Accept-Language`) que desbloquean sitios con bloqueo básico como LibreTexts.
- Salidas de herramientas en JSON limpio con etiqueta `untrusted: true` y prompt que exige `json.loads(...)` y comprobar `ok` antes de indexar.
- Nueva herramienta `analyze_video`: descarga vídeos públicos de YouTube con `yt-dlp`, muestrea hasta 30 fotogramas con ffmpeg en una hoja de contacto y la analiza con el modelo visual configurable (`qwen3.8-flash`). Permitió responder la pregunta 2 (máximo de especies de aves simultáneas: 3).
- Nueva herramienta `chess_analyze`: valida FEN con `python-chess` y usa Stockfish local (`ATLAS_STOCKFISH_PATH`) para devolver la mejor jugada; se añadió `chess` a las importaciones permitidas.
- `ATLAS_CODE_TIMEOUT_S=180` configurable para permitir herramientas lentas (análisis de vídeo) sin descontrolar el presupuesto por pregunta.
- Modelo alternativo `qwen3.8-flash` para reintentos de texto y visión (más rápido en visión y con menos errores de parseo que el modelo principal).
- Pruebas: **157 pruebas en verde**.

## 5. Fallos restantes (2/20)

1. **Pregunta 4 — imagen de puzzle de ajedrez:** el PNG se descargó y se analizó; el agente intentó resolverlo con búsqueda propia y agotó el tiempo. Se añadió `chess_analyze` con Stockfish y se comprobó que, con el FEN correcto (respetando las coordenadas giradas del tablero), Stockfish devuelve una mejor jugada, pero el agente todavía no completa de forma fiable la transcripción del tablero y la llamada a la herramienta en el tiempo disponible.
2. **Pregunta 15 — artículo Universe Today → paper → agencia NASA:** se resolvió una vez en una ejecución directa con `qwen3.8-flash`, pero los reintentos posteriores agotaron pasos y no se consolidó en el run enviado; se envió vacía por transparencia y reproducibilidad.

## 6. Integridad académica

- Todas las ejecuciones finales se realizaron con `atlas.security.integrity` activo y el prompt reforzado.
- El estado final no contiene URLs de ground truth/repositorios de soluciones en las evidencias (0 coincidencias).
- Los archivos de entrada usados son solo los adjuntos oficiales de la tarea (dataset `gaia-benchmark/GAIA` tras aceptar sus condiciones); no se consultó el dataset con respuestas ni repositorios de soluciones.
- Las mejoras son herramientas y prompts generales (vídeo, PDF remoto, cabeceras web, análisis de ajedrez); no se codificaron respuestas ni se usó la puntuación para seleccionar respuestas.

## 7. Artefactos y reproducibilidad

- Directorio de la ejecución: `.atlas/runs/20261214T225316Z-bfac555c/` (ignorado por Git; no se sube al repositorio).
- Buzón local de entrada: `.atlas/task_files/` (ignorado por Git; no se sube al repositorio).
- Exportaciones más recientes: `exports/results_20261215T142700Z.{json,csv,xlsx}` (y exportaciones posteriores en el mismo directorio).
- Pruebas automatizadas: **157 pruebas en verde** (`pytest`), `ruff check` y `mypy` sin errores, sin consumir la API oficial ni proveedores externos.
- Space público: `https://huggingface.co/spaces/ajmelper/Final_Assignment_Template` (hardware gratuito `zero-a10g`), usado como `agent_code`.

## 8. Limitaciones y siguientes pasos

1. **Resultado oficial:** **70.0 % (14/20)**. Supera el mínimo del 30 % y el objetivo del 60 %; el techo local de completadas es 90 % (18/20).
2. **Margen de mejora:** resolver de forma fiable las preguntas 4 y 15 y revisar posibles errores entre las 4 respuestas completadas no coincidentes. Cualquier envío futuro debe partir de ejecuciones reales del agente y de respuestas registradas.
