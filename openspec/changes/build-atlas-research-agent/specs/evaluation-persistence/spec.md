## Purpose

Define la ejecución completa y trazable de las 20 preguntas del benchmark, la persistencia y reanudación de ejecuciones interrumpidas, la exportación de resultados y la separación estricta entre ejecutar la evaluación y enviar las respuestas a la API oficial.

## ADDED Requirements

### Requirement: REQ-EVAL-01 Evaluación completa de las 20 preguntas
El gestor de evaluación SHALL obtener las 20 preguntas de la API oficial y SHALL ejecutar el agente sobre todas ellas, sin excluir, saltar ni seleccionar preguntas por dificultad, tipo o resultado esperado. El fallo de una pregunta SHALL aislarse y SHALL NOT abortar la evaluación del resto.

#### Scenario: Ejecución de la lista completa
- **WHEN** el usuario inicia una evaluación nueva con la API devolviendo 20 preguntas
- **THEN** el gestor programa las 20 tareas y cada una alcanza un estado terminal

#### Scenario: Fallo aislado de una pregunta
- **WHEN** una pregunta falla por un error no recuperable del agente o de una herramienta
- **THEN** esa tarea se marca como fallida con su error y las demás preguntas continúan ejecutándose

#### Scenario: Lista incompleta desde la API
- **WHEN** la API devuelve una lista con un número de preguntas distinto de 20 o con elementos inválidos
- **THEN** el gestor informa de la anomalía y no simula ni rellena preguntas ausentes

### Requirement: REQ-EVAL-02 Checkpoint y reanudación
El gestor SHALL persistir el estado de cada tarea de forma atómica en el almacenamiento local de ejecuciones después de cada transición relevante. Una ejecución interrumpida SHALL poder reanudarse sin volver a ejecutar las tareas completadas, salvo que el usuario solicite explícitamente una repetición forzada. Las tareas que quedaron en estado en curso al interrumpirse SHALL tratarse como pendientes al reanudar.

#### Scenario: Reanudación tras interrupción
- **WHEN** una ejecución se interrumpe tras completar 8 de 20 tareas y el usuario pulsa reanudar
- **THEN** el gestor conserva las 8 respuestas completadas y ejecuta solo las 12 restantes

#### Scenario: Repetición forzada
- **WHEN** el usuario solicita repetir una tarea completada o toda la evaluación
- **THEN** el gestor vuelve a ejecutar las tareas indicadas y sustituye sus resultados anteriores conservando el historial de la ejecución previa

#### Scenario: Escritura atómica
- **WHEN** el proceso se interrumpe durante la escritura del resultado de una tarea
- **THEN** el estado persistido anterior de esa tarea permanece legible y no queda un archivo parcial corrupto

### Requirement: REQ-EVAL-03 Separación entre ejecución, exportación y envío
El sistema SHALL mantener separadas las acciones de ejecutar la evaluación, exportar resultados y enviar respuestas a la API oficial. Ejecutar o reanudar la evaluación y exportar resultados SHALL NOT invocar `POST /submit`. El envío oficial SHALL requerir una acción explícita e independiente del usuario y SHALL utilizar la última respuesta registrada de cada una de las 20 tareas.

#### Scenario: Ejecutar sin enviar
- **WHEN** el usuario completa una evaluación de 20 preguntas
- **THEN** no se ha realizado ninguna petición a `POST /submit` hasta que el usuario pulsa el botón de envío

#### Scenario: Exportar sin enviar
- **WHEN** el usuario exporta los resultados a un archivo
- **THEN** el archivo se genera y no se realiza ninguna petición de envío

#### Scenario: Envío explícito
- **WHEN** el usuario pulsa el botón independiente de envío con una sesión autenticada
- **THEN** el sistema construye el envío con las 20 tareas y muestra la puntuación oficial devuelta por la API

### Requirement: REQ-EVAL-04 Métricas y traza por tarea
El gestor SHALL registrar por cada tarea: identificador, estado, respuesta enviable, tiempo de ejecución, herramientas utilizadas, pasos, errores y reintentos, tokens de entrada y salida cuando estén disponibles, coste estimado cuando existan precios configurados y marcas temporales de inicio y fin. La respuesta y las evidencias SHALL almacenarse en campos separados.

#### Scenario: Métricas completas de una tarea
- **WHEN** una tarea finaliza correctamente con uso de tokens informado
- **THEN** el registro de la tarea contiene todos los campos de métricas disponibles y la respuesta separada de las evidencias

#### Scenario: Tarea fallida
- **WHEN** una tarea termina en error
- **THEN** el registro conserva el estado fallido, el tipo de error, los reintentos y el tiempo transcurrido hasta el fallo

### Requirement: REQ-EVAL-05 Exportación de resultados
El sistema SHALL permitir exportar los resultados de una ejecución en JSON, CSV y XLSX. La exportación SHALL incluir las 20 tareas con su estado, respuesta enviable, herramientas, duración, errores y reintentos, tokens y coste cuando existan, sin incluir secretos ni credenciales.

#### Scenario: Exportación completa
- **WHEN** el usuario solicita exportar una ejecución con 20 tareas en estado terminal
- **THEN** el sistema genera un archivo descargable con las 20 filas y las columnas de métricas y respuestas

#### Scenario: Exportación con tareas pendientes
- **WHEN** el usuario exporta una ejecución parcial
- **THEN** el archivo incluye las tareas en su estado actual sin inventar respuestas para las pendientes

### Requirement: REQ-EVAL-06 Pruebas sin consumo del benchmark
Las pruebas automatizadas SHALL usar preguntas sintéticas y dobles de prueba (mocks) de la API oficial y de los proveedores de modelo, búsqueda y multimodalidad. Las pruebas automatizadas SHALL NOT invocar la API oficial de evaluación, proveedores externos de pago ni descargar el dataset GAIA con respuestas.

#### Scenario: Suite de pruebas aislada
- **WHEN** se ejecuta la suite de pruebas automatizadas sin credenciales externas y sin conexión a la API de evaluación
- **THEN** todas las pruebas que dependen de servicios externos usan dobles locales y la suite pasa sin consumir la API oficial
