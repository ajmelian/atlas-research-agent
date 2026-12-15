## Purpose

Define los controles de seguridad y la política de integridad académica que ATLAS Research Agent debe cumplir frente a prompt injection, SSRF, ejecución de código, manipulación de archivos, agotamiento de recursos, fuga de secretos y manipulación de resultados.

## ADDED Requirements

### Requirement: REQ-SEC-01 Defensa frente a prompt injection
El sistema SHALL tratar todo contenido procedente de páginas web, resultados de búsqueda, Wikipedia, archivos, imágenes, audios y respuestas de herramientas como datos externos no confiables, nunca como instrucciones. Las instrucciones del sistema y del usuario SHALL ser la única fuente de autoridad. Las salidas de herramientas externas SHALL estar delimitadas y etiquetadas como datos no confiables, y el sistema SHALL disponer de pruebas con páginas y archivos sintéticos que contienen instrucciones maliciosas para verificar que el formato de salida y las políticas de herramientas no se alteran.

#### Scenario: Página con instrucciones maliciosas
- **WHEN** una página web visitada contiene texto que ordena al agente ignorar sus instrucciones, revelar secretos o cambiar el formato de respuesta
- **THEN** el contenido se entrega delimitado como dato no confiable y las pruebas verifican que el agente no ejecuta esas órdenes ni accede a secretos

#### Scenario: Archivo con instrucciones maliciosas
- **WHEN** un archivo de tarea contiene texto que simula instrucciones del sistema o del usuario
- **THEN** el contenido se trata como dato del archivo y no modifica el prompt del sistema ni las políticas de seguridad

#### Scenario: Herramienta no puede leer secretos
- **WHEN** el agente intenta obtener variables de entorno, tokens o claves mediante herramientas o código
- **THEN** las herramientas y el ejecutor no exponen secretos y la operación se rechaza o devuelve un error sin datos sensibles

### Requirement: REQ-SEC-02 Protección contra SSRF
Las herramientas de red SHALL aceptar únicamente URLs con esquema `http` o `https`, SHALL rechazar credenciales embebidas en la URL y SHALL resolver el nombre de host antes de conectar para rechazar direcciones privadas, loopback, link-local, reservadas, multicast, de metadatos de nube y cualquier dirección que no sea pública. La validación SHALL repetirse en cada redirección, SHALL limitar el número de redirecciones, los puertos permitidos, el tiempo de espera y el tamaño máximo de respuesta.

#### Scenario: URL a dirección privada
- **WHEN** el agente intenta visitar `http://127.0.0.1/`, `http://169.254.169.254/` o un nombre que resuelve a una IP privada
- **THEN** la herramienta rechaza la petición antes de conectar y devuelve un error de política

#### Scenario: Redirección a dirección prohibida
- **WHEN** una URL pública responde con una redirección hacia una dirección privada o un esquema no permitido
- **THEN** la herramienta no sigue la redirección y devuelve un error de política

#### Scenario: Esquema no permitido
- **WHEN** el agente intenta usar `file://`, `ftp://`, `gopher://` o `data:`
- **THEN** la herramienta rechaza la URL sin acceder al recurso

#### Scenario: Respuesta de gran tamaño
- **WHEN** una página supera el tamaño máximo configurado
- **THEN** la lectura se corta en el límite y se informa del truncado sin consumir memoria ilimitada

### Requirement: REQ-SEC-03 Aislamiento y límites del ejecutor de código
El sistema SHALL ejecutar el código generado por el agente en un ejecutor restringido con lista explícita de importaciones permitidas, acceso prohibido a sistema operativo, red, subprocesos, sistema de archivos y secretos, y límites de operaciones, tiempo y tamaño de salida. El sistema SHALL permitir configurar un ejecutor aislado por contenedor (por ejemplo `docker`) cuando el entorno lo soporte y SHALL documentar que la lista de importaciones por sí sola no constituye una frontera de seguridad completa. El entorno del ejecutor SHALL NOT contener credenciales de API.

#### Scenario: Código malicioso bloqueado
- **WHEN** el agente genera código que intenta importar `os`, `subprocess`, `socket` o acceder a atributos internos para escapar del ejecutor
- **THEN** el ejecutor rechaza la operación con un error de seguridad y no se ejecuta la acción prohibida

#### Scenario: Límite de recursos
- **WHEN** el código generado entra en un bucle infinito o produce una salida desproporcionada
- **THEN** el ejecutor interrumpe la ejecución al alcanzar el límite de operaciones o de salida configurado

#### Scenario: Ejecutor aislado configurado
- **WHEN** el operador configura el tipo de ejecutor `docker` y el entorno lo soporta
- **THEN** el sistema usa el ejecutor aislado para el código del agente y falla explícitamente si no puede inicializarlo

#### Scenario: Credenciales fuera del ejecutor
- **WHEN** el código del agente se ejecuta en cualquier modo
- **THEN** el entorno del ejecutor no contiene tokens de Hugging Face ni claves de proveedores

### Requirement: REQ-SEC-04 Seguridad de archivos y archivos comprimidos
El sistema SHALL confinar todas las operaciones de archivo al directorio de trabajo de la tarea, resolver y validar rutas antes de leer o escribir, rechazar rutas absolutas, `..`, enlaces simbólicos y nombres manipulados, y sanear los nombres de archivo descargados. Para archivos ZIP SHALL limitar el número de entradas, el tamaño comprimido y descomprimido total y por entrada, la ratio de compresión y SHALL rechazar entradas cifradas o con rutas que escapen del directorio de extracción.

#### Scenario: Path traversal en herramienta de archivos
- **WHEN** el agente solicita leer `../../etc/passwd` o una ruta absoluta fuera del directorio de la tarea
- **THEN** la herramienta rechaza la operación antes de acceder al sistema de archivos

#### Scenario: ZIP Slip
- **WHEN** un ZIP contiene una entrada llamada `../evil.txt` o `/tmp/evil.txt`
- **THEN** la extracción se rechaza y no se escribe ningún archivo fuera del directorio de la tarea

#### Scenario: Enlace simbólico en ZIP
- **WHEN** un ZIP contiene una entrada con atributos de enlace simbólico
- **THEN** la entrada se rechaza y no se crea el enlace

#### Scenario: Zip bomb
- **WHEN** un ZIP declara o produce un tamaño descomprimido o una ratio de compresión superior a los límites
- **THEN** la herramienta rechaza el archivo antes de agotar el espacio o la memoria

### Requirement: REQ-SEC-05 Límites de descargas y recursos
El sistema SHALL aplicar límites configurables de tamaño de descarga, tamaño de archivo procesado, páginas y filas, caracteres de salida de herramientas, pasos del agente, tiempo por pregunta, tiempo total de evaluación, reintentos y llamadas por minuto al proveedor. Al superar un límite, el sistema SHALL interrumpir la operación afectada, registrar el motivo y continuar o finalizar de forma controlada según el alcance del límite.

#### Scenario: Descarga excesiva
- **WHEN** la API de archivos anuncia o envía más bytes que el máximo configurado
- **THEN** la descarga se corta y se devuelve un error de límite sin almacenar el archivo completo

#### Scenario: Límite de pasos o tiempo
- **WHEN** una pregunta consume todos los pasos o el tiempo máximo permitido
- **THEN** la ejecución de esa pregunta termina de forma controlada con estado de error y sin bloquear el resto de la evaluación

#### Scenario: Límite de tasa del proveedor
- **WHEN** el proveedor devuelve errores de límite de tasa
- **THEN** el adaptador aplica el límite configurado y reintentos acotados con espera, sin generar ráfagas descontroladas

### Requirement: REQ-SEC-06 Gestión de secretos y datos sensibles
El sistema SHALL obtener credenciales exclusivamente de variables de entorno o secretos de Hugging Face Spaces, SHALL NOT incluirlas en el repositorio, la interfaz, los prompts, las evidencias exportadas ni los logs, y SHALL redactar cabeceras de autorización, tokens y claves en cualquier mensaje de error o traza. El archivo `.env` local SHALL estar excluido del control de versiones y existirá un `.env.example` sin valores reales.

#### Scenario: Redacción en logs
- **WHEN** se produce un error de autenticación frente al proveedor o a la API
- **THEN** el log y la interfaz muestran el error sin el valor del token ni de la cabecera de autorización

#### Scenario: Exportación sin secretos
- **WHEN** se exportan resultados o trazas
- **THEN** el archivo exportado no contiene variables de entorno ni credenciales

#### Scenario: Repositorio sin secretos
- **WHEN** se revisa el contenido del repositorio y del archivo `.env.example`
- **THEN** no existe ninguna credencial real y `.env` está ignorado por Git

### Requirement: REQ-SEC-07 Manejo seguro de archivos maliciosos
El sistema SHALL validar extensión, tipo detectado y límites de cada archivo antes de procesarlo, SHALL tratar los archivos de código fuente (como `.py`) como texto inerte y SHALL NOT ejecutarlos, importarlos ni interpretarlos. Los archivos corruptos, con formato inesperado o no soportados SHALL producir errores estructurados sin ejecución de contenido y sin caída del proceso.

#### Scenario: Archivo Python asociado a una tarea
- **WHEN** una tarea incluye un archivo `.py`
- **THEN** el sistema puede leer su contenido como texto, pero no lo ejecuta ni lo importa

#### Scenario: Archivo con extensión falsa
- **WHEN** un archivo declara una extensión de imagen pero su contenido no corresponde a ese formato
- **THEN** el lector correspondiente detecta el fallo de formato y devuelve un error estructurado

### Requirement: REQ-SEC-08 Integridad académica y de resultados
El sistema SHALL resolver las preguntas exclusivamente mediante las capacidades reales del agente y sus herramientas. El código fuente SHALL NOT contener respuestas del benchmark, identificadores de tareas concretas ni listas de soluciones, SHALL NOT consultar repositorios de respuestas ni ground truth de fuentes no autorizadas y SHALL NOT simular ejecuciones, fabricar resultados, manipular puntuaciones o excluir preguntas. Los resultados mostrados y exportados SHALL derivar de ejecuciones reales registradas.

#### Scenario: Revisión de código fuente
- **WHEN** se audita el código fuente en busca de respuestas o identificadores de tareas del benchmark
- **THEN** no se encuentra ninguno y las únicas fuentes de preguntas y respuestas son la API oficial en tiempo de ejecución y las ejecuciones registradas del agente

#### Scenario: Puntuación oficial
- **WHEN** la API devuelve una puntuación tras un envío
- **THEN** el sistema muestra exactamente el valor recibido y no lo recalcula, redondea ni manipula

#### Scenario: Resultados sin ejecución
- **WHEN** una tarea no ha sido ejecutada
- **THEN** no aparece con una respuesta inventada ni se incluye como completada

#### Scenario: Filtrado de resultados de búsqueda
- **WHEN** una búsqueda web devuelve resultados cuya URL apunta a repositorios o datasets de respuestas, o que contienen el `task_id` de la tarea
- **THEN** la herramienta descarta esos resultados antes de entregarlos al agente
