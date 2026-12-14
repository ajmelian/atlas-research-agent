## Purpose

Define la integración observable con la API oficial de evaluación del curso: obtención de preguntas y pregunta aleatoria, descarga de archivos por tarea, construcción y envío de respuestas y comportamiento ante errores de conectividad.

## ADDED Requirements

### Requirement: REQ-API-01 Obtención de preguntas
El cliente SHALL obtener las preguntas mediante `GET /questions` y una pregunta individual mediante `GET /random-question`, usando como URL base por defecto `https://agents-course-unit4-scoring.hf.space` o el valor de la variable de entorno correspondiente. El cliente SHALL validar que cada elemento contiene `task_id`, `question`, `Level` y `file_name` y SHALL mapearlos a un modelo de datos tipado sin descartar preguntas ni modificar su enunciado. El código fuente SHALL NOT contener identificadores de tareas, enunciados ni respuestas concretas.

#### Scenario: Lista completa de preguntas
- **WHEN** el cliente solicita todas las preguntas y la API responde con la lista de 20 elementos
- **THEN** el cliente devuelve 20 modelos de pregunta en el mismo orden recibido, conservando todos sus campos

#### Scenario: Pregunta aleatoria
- **WHEN** el cliente solicita una pregunta aleatoria
- **THEN** el cliente devuelve un único modelo de pregunta validado

#### Scenario: Respuesta con esquema inválido
- **WHEN** la API devuelve un elemento al que le falta un campo obligatorio o tiene un tipo inesperado
- **THEN** el cliente devuelve un error de contrato y no continúa silenciosamente con datos corruptos

### Requirement: REQ-API-02 Descarga de archivos de tarea
El cliente SHALL descargar el archivo asociado a una tarea mediante `GET /files/{task_id}`, aceptando respuestas binarias y distinguiendo los errores 403, 404, 422, 5xx y los fallos de red. El cliente SHALL transmitir el contenido en flujo con un tamaño máximo configurable y SHALL exponer el tipo de contenido y el nombre devueltos por la API como datos no confiables que deben validarse antes de su uso.

#### Scenario: Archivo disponible
- **WHEN** la API responde 200 con un flujo binario dentro del tamaño máximo
- **THEN** el cliente devuelve el flujo o los bytes y los metadatos de tipo de contenido

#### Scenario: Archivo no asociado
- **WHEN** la API responde 404
- **THEN** el cliente devuelve un error tipado no reintentable que identifica el `task_id` solicitado y el detalle devuelto por la API

#### Scenario: Acceso denegado
- **WHEN** la API responde 403
- **THEN** el cliente devuelve un error de acceso denegado no reintentable

### Requirement: REQ-API-03 Construcción y envío de respuestas
El cliente SHALL construir el cuerpo de `POST /submit` con el esquema `Submission` verificado: `username` no vacío, `agent_code` de al menos 10 caracteres y `answers` como lista de objetos con `task_id` y `submitted_answer`. El nombre de usuario SHALL obtenerse del perfil autenticado de Gradio y SHALL NOT codificarse en el repositorio. La URL de código SHALL construirse dinámicamente desde la variable `SPACE_ID` como `https://huggingface.co/spaces/{SPACE_ID}/tree/main` cuando esté disponible; si no está disponible, el envío SHALL permanecer deshabilitado en lugar de inventar una URL. Cada `submitted_answer` SHALL enviarse como cadena de texto.

#### Scenario: Envío con identidad y Space disponibles
- **WHEN** existe un perfil OAuth autenticado y `SPACE_ID` está definido y el usuario solicita el envío
- **THEN** el cliente envía al endpoint `/submit` un cuerpo con el `username` del perfil, la URL de código derivada de `SPACE_ID` y la lista de respuestas registradas

#### Scenario: Envío sin sesión autenticada
- **WHEN** no hay perfil OAuth autenticado
- **THEN** el sistema no construye ni envía la petición de envío y muestra un mensaje pidiendo iniciar sesión

#### Scenario: Envío sin SPACE_ID
- **WHEN** la aplicación se ejecuta fuera de un Space sin `SPACE_ID` definido
- **THEN** el envío oficial está deshabilitado y la interfaz explica que la URL del código no puede determinarse

#### Scenario: Respuesta de puntuación
- **WHEN** la API responde correctamente al envío
- **THEN** el cliente devuelve y la interfaz muestra `score`, `correct_count`, `total_attempted`, `message` y `timestamp` sin recalcular ni alterar la puntuación oficial

### Requirement: REQ-API-04 Resiliencia de conectividad
El cliente SHALL aplicar tiempos máximos de conexión y lectura, SHALL reintentar con espera exponencial y jitter solo los errores transitorios (tiempos agotados, errores de conexión, HTTP 429 y 5xx) hasta un máximo configurable y SHALL NOT reintentar errores 4xx no transitorios. Los errores SHALL propagarse como excepciones tipadas con contexto suficiente para la interfaz y los logs, sin incluir cabeceras de autorización ni cuerpos que contengan secretos.

#### Scenario: Error transitorio seguido de éxito
- **WHEN** la primera petición agota el tiempo de espera y la segunda responde correctamente
- **THEN** el cliente devuelve el resultado correcto y registra un reintento

#### Scenario: Error 404 en descarga de archivo
- **WHEN** la descarga de un archivo responde 404
- **THEN** el cliente no reintenta la petición y devuelve inmediatamente el error tipado

#### Scenario: Reintentos agotados
- **WHEN** la API sigue devolviendo 503 tras agotar el máximo de reintentos
- **THEN** el cliente devuelve un error de disponibilidad con el número de intentos realizados
