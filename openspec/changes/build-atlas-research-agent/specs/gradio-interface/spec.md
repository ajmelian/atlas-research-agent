## Purpose

Define la interfaz web Gradio de ATLAS Research Agent: autenticación con Hugging Face, configuración no sensible del modelo, modos de prueba, evaluación con progreso, tabla de resultados, exportación y envío independiente de la puntuación oficial.

## ADDED Requirements

### Requirement: REQ-UI-01 Identidad, autenticación y presentación
La interfaz SHALL titularse `ATLAS Research Agent` y SHALL ofrecer inicio de sesión con Hugging Face mediante `gr.LoginButton` y perfil OAuth. La interfaz y los logs SHALL mostrar el nombre de usuario autenticado cuando exista, SHALL NOT mostrar secretos ni tokens y SHALL funcionar sin sesión para las acciones que no requieran identidad, indicando claramente cuándo se requiere iniciar sesión.

#### Scenario: Usuario autenticado
- **WHEN** el usuario inicia sesión con Hugging Face
- **THEN** la interfaz muestra su nombre de usuario y habilita las acciones que requieren identidad, incluido el envío oficial

#### Scenario: Usuario sin autenticar
- **WHEN** no hay sesión iniciada
- **THEN** la interfaz no muestra ningún username inventado y el envío oficial permanece deshabilitado con un mensaje explicativo

#### Scenario: Sin exposición de secretos
- **WHEN** la interfaz muestra configuración, estado, errores o tablas de resultados
- **THEN** ningún token, clave de API ni variable secreta aparece en la pantalla

### Requirement: REQ-UI-02 Configuración no sensible del modelo
La interfaz SHALL permitir al usuario configurar o revisar valores no sensibles del modelo, como proveedor, identificador de modelo, temperatura, pasos máximos y esfuerzo o límite de tokens, dentro de los límites permitidos por el entorno. Las credenciales y claves de API SHALL configurarse exclusivamente mediante secretos del entorno y SHALL NOT solicitarse ni almacenarse en campos de la interfaz.

#### Scenario: Ajuste de parámetros no sensibles
- **WHEN** el usuario cambia el modelo o la temperatura en la interfaz y ejecuta una pregunta de prueba
- **THEN** el sistema aplica esa configuración a la ejecución sin solicitar ni registrar claves de API

#### Scenario: Intento de configuración fuera de límites
- **WHEN** el usuario introduce un valor fuera de los límites permitidos, como pasos máximos negativos o excesivos
- **THEN** la interfaz rechaza o acota el valor y muestra un mensaje de validación

### Requirement: REQ-UI-03 Prueba con pregunta personalizada y pregunta aleatoria
La interfaz SHALL permitir ejecutar el agente sobre una pregunta personalizada introducida por el usuario y sobre una pregunta aleatoria obtenida de `GET /random-question`. En ambos modos SHALL mostrarse la respuesta final limpia, el estado, las herramientas usadas, la duración, los errores y el uso de tokens o coste cuando estén disponibles.

#### Scenario: Pregunta personalizada
- **WHEN** el usuario introduce una pregunta sintética y pulsa ejecutar
- **THEN** la interfaz muestra el resultado del agente con sus métricas y sin enviar nada a la API de evaluación

#### Scenario: Pregunta aleatoria de GAIA
- **WHEN** el usuario pulsa obtener y ejecutar una pregunta aleatoria
- **THEN** la interfaz solicita `GET /random-question`, ejecuta el agente y muestra resultado y métricas sin llamar a `POST /submit`

### Requirement: REQ-UI-04 Evaluación completa con progreso y reanudación
La interfaz SHALL ofrecer acciones para iniciar una evaluación nueva, reanudar una ejecución existente y repetir tareas forzadamente. Durante la evaluación SHALL mostrar el progreso por pregunta (por ejemplo, tarea actual, completadas sobre total y estado), y SHALL actualizar la tabla de resultados a medida que termina cada pregunta.

#### Scenario: Inicio de evaluación
- **WHEN** el usuario inicia una evaluación nueva
- **THEN** la interfaz muestra el progreso de las 20 preguntas y actualiza el estado al completarse cada una

#### Scenario: Reanudación desde la interfaz
- **WHEN** existe una ejecución interrumpida y el usuario pulsa reanudar
- **THEN** la interfaz informa de cuántas tareas se reutilizan y cuántas se van a ejecutar

### Requirement: REQ-UI-05 Tabla de resultados y exportación
La interfaz SHALL mostrar una tabla de resultados con, al menos: identificador de tarea, estado, respuesta, herramientas utilizadas, tiempo de ejecución, errores o reintentos, tokens y coste cuando existan. La interfaz SHALL ofrecer un botón para exportar los resultados a JSON, CSV o XLSX.

#### Scenario: Tabla tras ejecución parcial
- **WHEN** la evaluación se interrumpe tras varias preguntas
- **THEN** la tabla muestra las tareas completadas, fallidas y pendientes con sus métricas disponibles

#### Scenario: Exportación desde la interfaz
- **WHEN** el usuario pulsa exportar
- **THEN** la interfaz entrega un archivo descargable con los resultados de la ejecución y sin secretos

### Requirement: REQ-UI-06 Envío oficial independiente y puntuación
La interfaz SHALL disponer de un botón de envío oficial independiente de los botones de ejecución y exportación. El botón SHALL estar habilitado solo cuando exista sesión autenticada, `SPACE_ID` esté disponible y las 20 tareas tengan estado terminal o el usuario haya confirmado explícitamente el envío con tareas pendientes o fallidas. Tras el envío, la interfaz SHALL mostrar la puntuación oficial, el número de aciertos, el total intentado, el mensaje y la marca temporal devueltos por la API, sin recalcularlos.

#### Scenario: Envío correcto
- **WHEN** el usuario autenticado pulsa el botón de envío con las 20 tareas completadas
- **THEN** la interfaz envía las respuestas, recibe la respuesta de la API y muestra la puntuación oficial

#### Scenario: Envío bloqueado sin autenticación o sin SPACE_ID
- **WHEN** falta la sesión o falta `SPACE_ID`
- **THEN** el botón de envío está deshabilitado y se muestra el motivo

#### Scenario: Error de envío
- **WHEN** la API rechaza el envío o no responde
- **THEN** la interfaz muestra el error de forma comprensible, conserva los resultados locales y permite reintentar el envío sin perder las respuestas

### Requirement: REQ-UI-07 Operación compatible con CPU gratuito
La interfaz SHALL ejecutarse en un único proceso con cola de Gradio y concurrencia de evaluación configurable con valor por defecto 1, de modo que no se lancen ejecuciones simultáneas que agoten la cuota del proveedor o los recursos del Space. Las ejecuciones largas SHALL actualizar el progreso de forma incremental y SHALL NOT bloquear la consulta del estado ya registrado.

#### Scenario: Cola con concurrencia uno
- **WHEN** dos usuarios intentan iniciar una evaluación al mismo tiempo con la configuración por defecto
- **THEN** las ejecuciones se serializan en la cola y no consumen el proveedor en paralelo

#### Scenario: Progreso incremental
- **WHEN** una evaluación está en curso
- **THEN** la interfaz refleja el avance tras cada pregunta sin esperar a que terminen las 20
