## Purpose

Define el contrato observable de las once herramientas obligatorias del agente, incluyendo entradas, salidas, límites, comportamiento ante errores y la obligación de tratar todo contenido externo como datos no confiables.

## ADDED Requirements

### Requirement: REQ-TOOL-01 Búsqueda web
El sistema SHALL ofrecer una herramienta de búsqueda web que devuelva una lista acotada de resultados con título, URL y fragmento relevante. El proveedor de búsqueda SHALL ser configurable y el valor por defecto SHALL ser un proveedor gratuito sin clave. La herramienta SHALL limitar el número de resultados, aplicar un tiempo máximo de espera y devolver un error estructurado cuando el proveedor falle, sin inventar resultados.

#### Scenario: Búsqueda con resultados
- **WHEN** el agente busca una consulta sintética con el proveedor simulado o real disponible
- **THEN** la herramienta devuelve entre uno y el máximo configurado de resultados, cada uno con título, URL y fragmento

#### Scenario: Proveedor sin resultados
- **WHEN** el proveedor devuelve una lista vacía
- **THEN** la herramienta informa de que no hay resultados y no fabrica entradas

#### Scenario: Fallo del proveedor
- **WHEN** el proveedor agota el tiempo de espera o devuelve un error
- **THEN** la herramienta devuelve un error estructurado que el agente puede interpretar y reintentar según el presupuesto

### Requirement: REQ-TOOL-02 Visita de páginas web
El sistema SHALL ofrecer una herramienta para recuperar el contenido de una URL y extraer el texto útil, eliminando scripts, estilos y elementos de navegación. La herramienta SHALL preservar el título y la URL final, truncar el texto a un máximo configurable, aplicar los controles anti-SSRF del requisito REQ-SEC-02 y marcar el contenido recuperado como datos externos no confiables.

#### Scenario: Página HTML válida
- **WHEN** el agente visita una página HTML permitida
- **THEN** la herramienta devuelve la URL final, el título y el texto limpio truncado al límite configurado, delimitado como contenido externo no confiable

#### Scenario: URL bloqueada por política
- **WHEN** el agente intenta visitar una URL que apunta a una dirección privada, local o a un esquema no permitido
- **THEN** la herramienta rechaza la petición antes de conectar y devuelve un error de política

#### Scenario: Contenido no textual
- **WHEN** la URL devuelve un tipo de contenido no soportado para extracción de texto
- **THEN** la herramienta informa del tipo recibido y no intenta interpretarlo como HTML

#### Scenario: PDF remoto
- **WHEN** la URL devuelve un PDF dentro de los límites de tamaño
- **THEN** la herramienta extrae su texto con PyMuPDF, lo trunca al máximo configurado y lo devuelve delimitado como contenido externo no confiable

### Requirement: REQ-TOOL-03 Búsqueda en Wikipedia
El sistema SHALL ofrecer una herramienta de consulta enciclopédica contra la API pública de Wikipedia, configurable por idioma, que devuelva resumen, URL de referencia y enlaces o referencias relevantes. La herramienta SHALL limitar el número de resultados, tratar las respuestas como contenido externo no confiable y devolver errores estructurados ante fallos o ausencia de resultados.

#### Scenario: Consulta con artículo encontrado
- **WHEN** el agente busca un término sintético que existe en Wikipedia
- **THEN** la herramienta devuelve al menos un resultado con título, resumen, URL y referencias, dentro del límite configurado

#### Scenario: Artículo inexistente
- **WHEN** la búsqueda no encuentra coincidencias
- **THEN** la herramienta informa de la ausencia de resultados sin inventar contenido

### Requirement: REQ-TOOL-04 Descarga de archivos de tarea
El sistema SHALL ofrecer una herramienta para descargar el archivo asociado a la tarea GAIA en curso mediante `GET /files/{task_id}`, validando que el `task_id` corresponde a la pregunta actual. La herramienta SHALL aplicar límites de tamaño, tiempo de espera y número de reintentos, SHALL derivar el nombre local del archivo desde metadatos saneados del enunciado y nunca desde cabeceras o rutas no confiables, y SHALL devolver la ruta local confinada al directorio de la tarea junto con tipo y tamaño.

#### Scenario: Descarga correcta
- **WHEN** la tarea en curso tiene un archivo asociado y la API responde con el contenido binario
- **THEN** la herramienta guarda el archivo en el directorio de la tarea con un nombre saneado y devuelve su ruta local, tamaño y tipo detectado

#### Scenario: Tarea sin archivo o archivo no disponible
- **WHEN** la API responde 404 indicando que no hay archivo asociado
- **THEN** la herramienta devuelve un error estructurado no reintentable que indica la ausencia del archivo y no aborta la evaluación completa

#### Scenario: Archivo que excede el tamaño máximo
- **WHEN** el contenido anunciado o recibido supera el límite configurado
- **THEN** la descarga se interrumpe, no se deja un archivo parcial utilizable y se devuelve un error de límite excedido

### Requirement: REQ-TOOL-05 Lector de PDF
El sistema SHALL ofrecer una herramienta para extraer texto y metadatos de documentos PDF mediante PyMuPDF, con soporte opcional de rango de páginas y límites configurables de páginas, caracteres y tamaño de archivo. La herramienta SHALL validar que el archivo está dentro del directorio de la tarea, SHALL informar de páginas sin texto extraíble y SHALL devolver errores estructurados ante PDF corruptos o protegidos.

#### Scenario: PDF con texto
- **WHEN** el agente lee un PDF sintético con texto en varias páginas
- **THEN** la herramienta devuelve los metadatos disponibles y el texto por página dentro de los límites configurados

#### Scenario: PDF corrupto o protegido
- **WHEN** el archivo no es un PDF válido o requiere contraseña
- **THEN** la herramienta devuelve un error estructurado sin lanzar una excepción no controlada

#### Scenario: Ruta fuera del espacio de trabajo
- **WHEN** se solicita leer un PDF situado fuera del directorio de la tarea
- **THEN** la herramienta rechaza la operación

### Requirement: REQ-TOOL-06 Lector de hojas de cálculo y archivos tabulares
El sistema SHALL ofrecer una herramienta para procesar archivos XLSX, XLS, CSV y TSV compatibles, devolviendo hojas, columnas, tipos y filas dentro de límites configurables. La herramienta SHALL permitir operaciones de filtrado, ordenación, selección de columnas, agregaciones y cálculos sobre los datos sin exigir que el agente escriba código libre, y SHALL devolver errores estructurados ante formatos no soportados o archivos corruptos.

#### Scenario: Agregación sobre XLSX
- **WHEN** el agente solicita una agregación sobre una hoja de un XLSX sintético
- **THEN** la herramienta devuelve el resultado calculado junto con el número de filas consideradas y la hoja utilizada

#### Scenario: Filtrado y ordenación
- **WHEN** el agente aplica un filtro y un orden sobre un CSV sintético
- **THEN** la herramienta devuelve las filas resultantes en el orden solicitado dentro del límite de filas configurado

#### Scenario: Formato no soportado
- **WHEN** el archivo tiene una extensión o contenido no tabular no soportado
- **THEN** la herramienta devuelve un error estructurado que indica los formatos admitidos

### Requirement: REQ-TOOL-07 Calculadora Python controlada
El sistema SHALL ofrecer una herramienta de cálculo que ejecute expresiones y fragmentos acotados en un ejecutor restringido con importaciones permitidas explícitamente, sin acceso a red, sistema de archivos ni secretos, con límites de operaciones, tiempo y tamaño de salida. La herramienta SHALL devolver el resultado y los errores de ejecución de forma estructurada y SHALL registrar cada invocación.

#### Scenario: Cálculo numérico y estadístico
- **WHEN** el agente solicita el cálculo de una media, una desviación o una conversión de unidades con datos sintéticos
- **THEN** la herramienta devuelve el valor correcto con la precisión solicitada

#### Scenario: Importación no autorizada
- **WHEN** el código intenta importar un módulo fuera de la lista permitida o acceder a atributos prohibidos
- **THEN** el ejecutor rechaza la operación con un error de seguridad y no ejecuta el resto del código

#### Scenario: Bucle infinito o salida excesiva
- **WHEN** el código supera el límite de operaciones o genera una salida mayor que el máximo configurado
- **THEN** la ejecución se interrumpe y se devuelve un error de límite excedido

### Requirement: REQ-TOOL-08 Análisis de imágenes
El sistema SHALL ofrecer una herramienta para analizar imágenes mediante un modelo multimodal configurable y separado del modelo de razonamiento principal. La herramienta SHALL validar formato y tamaño de la imagen, SHALL registrar el modelo utilizado y SHALL devolver un error explícito cuando no haya modelo multimodal configurado o la llamada falle, sin inventar descripciones ni datos extraídos.

#### Scenario: Imagen analizada con modelo multimodal
- **WHEN** el agente analiza una imagen sintética y existe un modelo multimodal configurado que responde
- **THEN** la herramienta devuelve el texto descriptivo del modelo y registra el modelo empleado como evidencia

#### Scenario: Modelo multimodal no configurado
- **WHEN** el agente solicita analizar una imagen sin que exista configuración multimodal
- **THEN** la herramienta devuelve un error explícito de capacidad no configurada y el agente no fabrica una respuesta

#### Scenario: Imagen inválida o demasiado grande
- **WHEN** el archivo no es una imagen válida o supera el límite de tamaño o dimensiones
- **THEN** la herramienta rechaza el análisis con un error estructurado

### Requirement: REQ-TOOL-09 Transcripción de audio
El sistema SHALL ofrecer una herramienta para transcribir archivos de audio mediante un backend configurable, que podrá ser un proveedor externo compatible o un modelo local compatible con los recursos disponibles. La herramienta SHALL validar formato, tamaño y duración máximos, SHALL devolver la transcripción y los metadatos del backend y SHALL fallar de forma explícita cuando no haya backend disponible.

#### Scenario: Transcripción con backend configurado
- **WHEN** el agente transcribe un audio sintético con un backend simulado o real configurado
- **THEN** la herramienta devuelve el texto transcrito y el identificador del backend utilizado

#### Scenario: Backend no disponible
- **WHEN** no hay backend de transcripción configurado o el backend falla
- **THEN** la herramienta devuelve un error estructurado y el agente no inventa el contenido del audio

### Requirement: REQ-TOOL-10 Lector de archivos ZIP
El sistema SHALL ofrecer una herramienta para inspeccionar y extraer archivos ZIP dentro de un directorio confinado, aplicando los controles de seguridad de REQ-SEC-04. La herramienta SHALL listar entradas con tamaño y tipo, SHALL permitir extraer entradas seleccionadas y SHALL rechazar archivos con rutas inseguras, enlaces simbólicos, cifrado no soportado o límites excedidos.

#### Scenario: ZIP válido
- **WHEN** el agente inspecciona un ZIP sintético con entradas seguras
- **THEN** la herramienta lista las entradas y permite extraer las seleccionadas dentro del directorio de la tarea

#### Scenario: ZIP con ruta maliciosa
- **WHEN** una entrada del ZIP contiene `..`, ruta absoluta o un enlace simbólico
- **THEN** la extracción se rechaza y se devuelve un error de seguridad sin escribir fuera del directorio de la tarea

#### Scenario: ZIP bomb
- **WHEN** el tamaño descomprimido total o la ratio de compresión supera los límites configurados
- **THEN** la herramienta rechaza el archivo antes de descomprimirlo completamente

### Requirement: REQ-TOOL-11 Validador de respuestas
El sistema SHALL ofrecer una herramienta y un control determinista final que comprueben si una respuesta candidata cumple las restricciones de formato solicitadas en la pregunta, devolviendo un resultado estructurado con validez, problemas detectados y sugerencias no destructivas. El validador SHALL respetar REQ-ANS-01 y REQ-ANS-02 y SHALL conservar la respuesta candidata original.

#### Scenario: Respuesta conforme
- **WHEN** la respuesta cumple el formato solicitado
- **THEN** el validador devuelve válida y no modifica la respuesta

#### Scenario: Respuesta no conforme
- **WHEN** la respuesta incumple una restricción detectable, como incluir una explicación o un separador incorrecto
- **THEN** el validador devuelve no válida con la lista de problemas y permite al agente corregirla dentro de su presupuesto
