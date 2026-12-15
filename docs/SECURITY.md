# Seguridad — ATLAS Research Agent

**Estado:** propuesta de controles alineada con OpenSpec `security-controls` (REQ-SEC-01..08) y OWASP. Se implementará y verificará con pruebas en la fase TDD.

## 1. Modelo de amenazas

**Activos:** credenciales del proveedor (`HF_TOKEN`, claves de API), secretos del Space, integridad de la evaluación y de la puntuación oficial, sistema de archivos del Space y de la máquina local, cuota/coste del proveedor, privacidad de los datos de ejecución.

**Actores y fuentes no confiables:** contenido de páginas web, resultados de búsqueda, Wikipedia, archivos descargados (`.py`, `.xlsx`, PDF, audio, imagen, ZIP), respuestas de herramientas y salidas del modelo. El usuario de la interfaz se autentica con Hugging Face OAuth.

**Superficie de ataque:** herramientas de red (SSRF), descarga y procesamiento de archivos (path traversal, ZIP Slip, zip bomb, archivos maliciosos), ejecución de código generado por el LLM, inyección de prompts en contenido externo, exposición de secretos en logs/interfaz/exportaciones, agotamiento de recursos y cuota, manipulación de resultados.

## 2. Controles

### 2.1 Prompt injection (REQ-SEC-01)

- El prompt del sistema declara que todo contenido externo es dato no confiable y nunca instrucciones.
- Las observaciones de herramientas se delimitan con etiquetas (`UNTRUSTED_EXTERNAL_DATA_START/END`) y se truncan.
- El agente no puede obtener secretos mediante herramientas: ninguna herramienta lee variables de entorno ni acepta claves como argumento.
- Las decisiones sensibles (a quién se envía, qué URL de código se usa) no dependen del texto devuelto por herramientas, sino del perfil OAuth y `SPACE_ID`.
- Pruebas de seguridad con páginas y archivos sintéticos que contienen instrucciones maliciosas.

### 2.2 SSRF (REQ-SEC-02)

- Solo `http` y `https`; se rechazan credenciales embebidas (`user:pass@host`).
- Resolución DNS previa y rechazo de IPs privadas, loopback, link-local, reservadas, multicast, `0.0.0.0/8`, `169.254.169.254` (metadatos) y rangos IPv6 equivalentes.
- Revalidación en cada redirección; máximo de redirecciones configurable; puertos permitidos por defecto 80/443.
- Límite de tamaño de respuesta en streaming y timeout de conexión/lectura.
- La conexión debe usar la IP validada (o volver a validar el host resuelto) para reducir DNS rebinding.

### 2.3 Ejecución de código (REQ-SEC-03)

- `CodeAgent` usa `LocalPythonExecutor` con `additional_authorized_imports` mínimo (`math`, `statistics`, `re`, `json`, `datetime`, `collections`, `itertools`, `unicodedata`).
- `PythonCalculatorTool` reutiliza el ejecutor restringido; no se usa `eval`/`exec` nativos.
- Límites: operaciones máximas, tiempo máximo, longitud máxima de salida, `max_print_outputs_length`.
- Sin secretos en el entorno del ejecutor; sin acceso a red desde el código.
- Opción `ATLAS_EXECUTOR_TYPE=docker`: contenedor sin red, límites de CPU/memoria/tiempo; si se configura y no puede iniciarse, se falla explícitamente.
- **Riesgo residual:** `smolagents` documenta que `LocalPythonExecutor` no es un sandbox de seguridad completo. En Hugging Face Spaces CPU no hay Docker-in-Docker, por lo que el modo por defecto es local con defensa en profundidad y límites; no se ejecuta código de usuario final, solo código generado por el modelo bajo el presupuesto de pasos, y el proceso no contiene secretos accesibles vía importaciones permitidas.

### 2.4 Archivos y ZIP (REQ-SEC-04, REQ-SEC-07)

- Todo acceso a archivos pasa por `path_guard`: resolución de ruta, comprobación de que queda dentro del workspace de la tarea, rechazo de rutas absolutas, `..` y symlinks.
- Nombres de archivo descargados: solo `basename` saneado con extensión permitida; nunca se usa una ruta de cabecera `Content-Disposition` sin sanear.
- ZIP: límite de entradas, tamaño comprimido/descomprimido total y por entrada, ratio de compresión máxima, rechazo de cifrado, de rutas absolutas, de `..` y de entradas con bits de symlink. Se comprueba la ruta resuelta de cada entrada antes de escribir.
- Extensiones y tipo detectado: PDF, XLSX/XLS/CSV/TSV, PNG/JPG/WebP, MP3/WAV/M4A/OGG, ZIP, TXT/MD/JSON/CSV/PY (texto inerte).
- Los `.py` se leen como texto y nunca se ejecutan ni se importan.
- Archivos corruptos o con formato inesperado devuelven error estructurado.

### 2.5 Límites de recursos (REQ-SEC-05)

| Límite | Valor por defecto (configurable) |
|---|---|
| Descarga de archivo | 20 MB |
| Página web / PDF remoto | 8 MB, 20 000 caracteres, 15 s, 5 redirecciones |
| PDF | 50 páginas, 100 000 caracteres |
| Hojas de cálculo | 50 000 filas, 200 columnas |
| ZIP | 100 entradas, 50 MB descomprimido, ratio 100:1 |
| Imagen | 10 MB, 4096×4096 px |
| Audio | 25 MB, 10 min |
| Pasos del agente | 20 |
| Tiempo por pregunta | 300 s (configurable) |
| Reintentos de red | 2 (backoff exponencial con jitter) |
| Concurrencia de evaluación | 1 |
| Llamadas por minuto al proveedor | Configurable (`ATLAS_REQUESTS_PER_MINUTE`) |

### 2.6 Secretos (REQ-SEC-06)

- Credenciales solo en Hugging Face Secrets (Space) o variables de entorno (local); `.env` ignorado por Git y `.env.example` sin valores reales.
- La interfaz nunca muestra ni solicita claves; solo configuración no sensible.
- Logs, trazas y errores pasan por `redaction`: tokens, cabeceras `Authorization`, claves en query strings y variables cuyo nombre contenga `TOKEN`, `KEY`, `SECRET` o `PASSWORD`.
- Exportaciones y trazas no incluyen entorno ni credenciales.
- El ejecutor de código no recibe secretos.

### 2.7 Integridad académica y de resultados (REQ-SEC-08)

- Sin respuestas, identificadores de tareas ni listas de soluciones en el código fuente.
- Sin consulta a repositorios de respuestas, datasets con ground truth ni fuentes no autorizadas.
- Política de integridad aplicada en código (`atlas.security.integrity`): bloquea consultas de búsqueda que contengan el `task_id` de la tarea, UUIDs, frases como `expected answer`, `ground truth`, `answer key`, `questions_data` u `owl-sft`, y URLs con patrones de respuestas/soluciones (`expected_answer`, `ground_truth`, `gaia_validation`, `gaia-benchmark/GAIA`, `magentic_dataset`, trazas MAST, etc.). El prompt del agente también prohíbe explícitamente buscar ground truth. Además, `web_search` filtra los resultados cuya URL apunte a esas fuentes o que contengan el `task_id` en título, URL o fragmento. Pruebas en `tests/security/test_integrity_policy.py`.
- Las preguntas se obtienen solo de la API oficial en tiempo de ejecución.
- Se ejecutan las 20 preguntas sin exclusión selectiva.
- La puntuación mostrada es exactamente la devuelta por la API; no se recalcula ni se maquilla.
- Las ejecuciones simuladas solo existen en pruebas con dobles, nunca en la interfaz ni en resultados reales.

## 3. Amenazas residuales

- Prompt injection sofisticada que induzca al modelo a una respuesta incorrecta: mitigada, no eliminada.
- Escape del ejecutor local si el modelo encuentra un fallo del intérprete restringido: aceptado en CPU gratuito; usar Docker en entornos que lo permitan.
- Dependencia de proveedores externos (búsqueda, Wikipedia, modelo, audio): fallos o cambios de disponibilidad se manejan con errores explícitos.
- Endpoint `GET /files/{task_id}` devolviendo 404: riesgo funcional externo, no de seguridad; trazado en `docs/PHASE1_RESEARCH.md`.

## 4. Verificación

Pruebas automatizadas en `tests/security/`: SSRF (IPs privadas, redirecciones, esquemas), path traversal, ZIP Slip/symlink/zip bomb, importaciones prohibidas y escape del ejecutor, redacción de secretos, prompt injection en páginas y archivos sintéticos, límites de tamaño/tiempo y ausencia de secretos en exportaciones. Se ejecutan sin red y sin credenciales reales.
