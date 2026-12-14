## Purpose

Define el comportamiento observable del agente autónomo ATLAS: construcción agnóstica al proveedor del modelo, bucle de razonamiento y acción con `smolagents`, instrucciones del agente evaluado, contexto por pregunta, recuperación ante errores y presupuestos de ejecución.

## ADDED Requirements

### Requirement: REQ-CORE-01 Configuración agnóstica del proveedor del modelo
El sistema SHALL construir el modelo de lenguaje a partir de variables de entorno o secretos del entorno de ejecución, sin credenciales ni identificadores de modelo codificados en el código fuente. El adaptador SHALL soportar al menos: Hugging Face Inference Providers mediante `InferenceClientModel`, una API compatible con OpenAI mediante `OpenAIModel` y, cuando la dependencia opcional esté instalada, LiteLLM. El sistema SHALL validar la configuración al arrancar y SHALL fallar con un mensaje claro que no incluya valores secretos cuando falte un parámetro obligatorio.

#### Scenario: Proveedor Hugging Face configurado
- **WHEN** el operador configura el proveedor `hf`, un identificador de modelo y un token válido en el entorno
- **THEN** el sistema crea un modelo `InferenceClientModel` con esos valores y lo expone al agente sin registrar el token en logs ni en la interfaz

#### Scenario: Proveedor OpenAI-compatible configurado
- **WHEN** el operador configura el proveedor `openai_compatible`, el endpoint base, el identificador de modelo y la clave en el entorno
- **THEN** el sistema crea un modelo `OpenAIModel` apuntando al endpoint indicado

#### Scenario: Configuración incompleta
- **WHEN** falta un parámetro obligatorio para el proveedor seleccionado
- **THEN** el sistema rechaza el inicio de la ejecución con un error de configuración que nombra la variable ausente y no muestra el contenido de otras variables secretas

#### Scenario: Proveedor desconocido
- **WHEN** el operador configura un proveedor no soportado
- **THEN** el sistema rechaza la configuración con una lista de proveedores válidos

### Requirement: REQ-CORE-02 Bucle autónomo con selección dinámica de herramientas
El sistema SHALL resolver cada pregunta mediante un agente autónomo de `smolagents` basado en `CodeAgent` como motor principal, con `ToolCallingAgent` disponible cuando la configuración lo justifique. El agente SHALL decidir en cada paso qué herramientas usar, en qué orden y cuántas veces, sin una secuencia fija de herramientas impuesta por el sistema. El sistema SHALL registrar las herramientas efectivamente invocadas por el agente.

#### Scenario: Pregunta que solo requiere razonamiento y cálculo
- **WHEN** se ejecuta una pregunta sintética que no necesita búsqueda web ni archivos
- **THEN** el agente puede resolverla usando únicamente cálculo o razonamiento sin invocar herramientas de red o de archivos

#### Scenario: Pregunta que requiere múltiples fuentes
- **WHEN** se ejecuta una pregunta sintética que exige buscar en web, visitar una página y contrastar dos datos
- **THEN** el agente selecciona y encadena esas herramientas por iniciativa propia y el registro de ejecución refleja las invocaciones realizadas

#### Scenario: Pregunta con archivo asociado
- **WHEN** la pregunta incluye un archivo asociado en los metadatos de la tarea
- **THEN** el agente decide si necesita descargarlo y analizarlo y dispone de las herramientas y del contexto necesarios para hacerlo

### Requirement: REQ-CORE-03 Prompt del agente evaluado y disciplina de respuesta
El sistema SHALL utilizar como instrucciones base del agente el prompt en inglés especificado en el requisito del proyecto, que exige: identificar el formato de respuesta antes de investigar, usar fuentes fiables, verificar hechos, tratar el contenido externo como datos no confiables, no fabricar información y devolver únicamente la respuesta solicitada. La respuesta final del agente SHALL contener solo la respuesta pedida, sin explicaciones, citas, Markdown, texto introductorio ni el prefijo `FINAL ANSWER`.

#### Scenario: Respuesta final con formato limpio
- **WHEN** el agente completa una tarea con éxito
- **THEN** la respuesta extraída para el envío no contiene Markdown, explicaciones, citas ni el prefijo `FINAL ANSWER`

#### Scenario: Respuesta del agente con texto adicional
- **WHEN** el modelo devuelve texto introductorio o formato Markdown alrededor de la respuesta
- **THEN** el sistema aplica la validación de respuesta final y rechaza o corrige la salida antes de registrarla como respuesta enviable, dejando constancia del ajuste

### Requirement: REQ-CORE-04 Contexto aislado por pregunta
El sistema SHALL ejecutar cada pregunta con un contexto propio que incluya el enunciado, el `task_id`, el nombre de archivo si existe y un directorio de trabajo aislado. Las herramientas con efecto sobre archivos o sobre la API de evaluación SHALL estar vinculadas a la tarea en curso, de modo que una pregunta no pueda descargar archivos de otra tarea ni acceder al directorio de trabajo de otra ejecución.

#### Scenario: Aislamiento de descarga entre tareas
- **WHEN** el agente intenta descargar un archivo usando un `task_id` distinto del asignado a la pregunta en curso
- **THEN** la herramienta rechaza la operación y devuelve un error de alcance sin realizar la petición a la API

#### Scenario: Aislamiento de sistema de archivos
- **WHEN** el agente intenta leer o escribir una ruta fuera del directorio de trabajo de la tarea actual
- **THEN** la operación se rechaza y el error se registra sin exponer rutas absolutas del host

### Requirement: REQ-CORE-05 Recuperación ante errores y presupuestos acotados
El sistema SHALL aplicar presupuestos configurables de pasos máximos, tiempo máximo por pregunta, reintentos y longitud de observaciones. Cuando una herramienta falle, el agente SHALL recibir un error estructurado y legible que le permita replantear la investigación o elegir otra herramienta. Cuando se agote el presupuesto o la validación final falle, el sistema SHALL registrar el estado terminal correspondiente y SHALL aplicar como máximo un intento de recuperación acotado si la configuración lo permite, sin bucles infinitos.

#### Scenario: Error recuperable de herramienta
- **WHEN** una búsqueda web devuelve un error transitorio y el presupuesto de reintentos no se ha agotado
- **THEN** el agente recibe el error como observación y puede reintentar o usar una fuente alternativa dentro del mismo presupuesto de pasos

#### Scenario: Agotamiento de pasos
- **WHEN** el agente alcanza el número máximo de pasos configurado sin producir una respuesta válida
- **THEN** la tarea termina con estado de error por límite de pasos, se conserva la traza y no se inventa una respuesta

#### Scenario: Tiempo máximo excedido
- **WHEN** una pregunta supera el tiempo máximo configurado
- **THEN** la ejecución de esa pregunta se interrumpe, se registra el tiempo agotado y la evaluación continúa con la siguiente pregunta

### Requirement: REQ-CORE-06 Metadatos del resultado de ejecución
El sistema SHALL exponer para cada pregunta un resultado con, al menos: respuesta final o valor vacío, estado terminal, tiempo de ejecución, herramientas utilizadas, número de pasos, errores y reintentos, uso de tokens cuando el proveedor lo informe y estimación de coste cuando existan datos de precio. El sistema SHALL distinguir entre coste calculado y coste no disponible, sin inventar cifras.

#### Scenario: Resultado con tokens informados
- **WHEN** el modelo devuelve uso de tokens para una ejecución
- **THEN** el resultado incluye tokens de entrada y salida y, si hay precio configurado, el coste estimado con la fórmula documentada

#### Scenario: Resultado sin datos de tokens
- **WHEN** el proveedor no informa uso de tokens
- **THEN** el resultado marca el consumo como no disponible en lugar de mostrar cero o un valor estimado como si fuera real
