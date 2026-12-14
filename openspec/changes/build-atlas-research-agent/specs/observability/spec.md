## Purpose

Define la observabilidad de ATLAS Research Agent: trazas estructuradas y redactadas, contabilidad verificable de tokens y costes, y telemetría OpenTelemetry opcional que nunca expone datos sensibles.

## ADDED Requirements

### Requirement: REQ-OBS-01 Logs estructurados y trazas por ejecución
El sistema SHALL emitir logs estructurados en formato JSON con marca temporal, nivel, componente, `run_id`, `task_id` cuando aplique y duración de las operaciones relevantes. El sistema SHALL conservar una traza por ejecución y por tarea con los pasos del agente, las llamadas a herramientas, sus argumentos redactados, sus duraciones, sus resultados resumidos y los errores. Los logs y trazas SHALL redactar secretos y SHALL NOT volcar variables de entorno ni cabeceras de autorización.

#### Scenario: Traza de una pregunta
- **WHEN** el agente ejecuta una pregunta con varias herramientas
- **THEN** la traza contiene los pasos, las herramientas invocadas con su duración y estado, y el resultado final, sin secretos

#### Scenario: Error registrado
- **WHEN** una herramienta lanza una excepción
- **THEN** el error se registra con tipo, mensaje redactado y contexto de la tarea, y no interrumpe el registro de los pasos anteriores

#### Scenario: Redacción de secretos en trazas
- **WHEN** un mensaje de error contiene un token o una cabecera de autorización
- **THEN** el valor se sustituye por una marca de redacción antes de escribirlo en el log o en la traza

### Requirement: REQ-OBS-02 Contabilidad de tokens y costes
El sistema SHALL extraer el uso de tokens informado por el modelo o por `smolagents` y SHALL acumularlo por tarea y por ejecución. Cuando existan precios configurados para el modelo y proveedor, el sistema SHALL calcular el coste estimado con la fórmula `tokens_entrada * precio_entrada + tokens_salida * precio_salida` y SHALL documentar la unidad de precio. Cuando no existan datos de tokens o precios, el sistema SHALL mostrar `no disponible` y SHALL NOT inventar ni estimar valores no soportados.

#### Scenario: Cálculo de coste con precios configurados
- **WHEN** una tarea informa de tokens de entrada y salida y hay precios configurados para el modelo
- **THEN** el resultado incluye el coste estimado coherente con la fórmula y los precios configurados

#### Scenario: Precios no configurados
- **WHEN** el modelo informa de tokens pero no hay precios configurados
- **THEN** el resultado muestra los tokens y marca el coste como no disponible

#### Scenario: Uso de tokens ausente
- **WHEN** el proveedor no devuelve información de tokens
- **THEN** el resultado marca los tokens y el coste como no disponibles

### Requirement: REQ-OBS-03 Telemetría OpenTelemetry opcional
El sistema SHALL permitir habilitar exportación de trazas mediante OpenTelemetry cuando la dependencia opcional esté instalada y la variable de entorno correspondiente esté activada. La telemetría SHALL estar desactivada por defecto, SHALL fallar de forma no bloqueante si el exportador no está disponible y SHALL NOT incluir contenido sensible, prompts completos con datos privados ni secretos.

#### Scenario: Telemetría desactivada por defecto
- **WHEN** el operador no activa la variable de telemetría
- **THEN** el sistema no inicializa exportadores OpenTelemetry y funciona con los logs y trazas locales

#### Scenario: Dependencia opcional ausente
- **WHEN** la telemetría está activada pero el paquete opcional no está instalado
- **THEN** el sistema registra un aviso no bloqueante y continúa funcionando

#### Scenario: Atributos permitidos
- **WHEN** se exporta una traza OpenTelemetry
- **THEN** los atributos incluyen nombres de operación, duraciones, estados y conteos, sin secretos ni variables de entorno
