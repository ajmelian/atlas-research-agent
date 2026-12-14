## Purpose

Define la configuración por variables de entorno, la ejecución local reproducible en Ubuntu, el despliegue en Hugging Face Spaces con hardware CPU gratuito, la gestión de secretos y los controles de calidad del proyecto.

## ADDED Requirements

### Requirement: REQ-DEP-01 Configuración validada por entorno
El sistema SHALL centralizar la configuración en un módulo que lea variables de entorno con valores por defecto seguros y documentados, SHALL validar tipos y rangos al arrancar y SHALL exponer un resumen de configuración no sensible. El repositorio SHALL incluir un `.env.example` con todas las variables documentadas y sin valores secretos reales. Las variables relacionadas con credenciales SHALL usar los secretos del entorno y SHALL NOT tener valores por defecto.

#### Scenario: Arranque con configuración válida
- **WHEN** las variables obligatorias están definidas con valores válidos
- **THEN** el sistema arranca y expone la configuración no sensible sin mostrar claves

#### Scenario: Variable obligatoria ausente
- **WHEN** falta una variable obligatoria para el modo solicitado
- **THEN** el sistema informa del nombre de la variable y de cómo configurarla, sin iniciar ejecuciones incompletas

#### Scenario: Valores fuera de rango
- **WHEN** una variable numérica está fuera del rango permitido
- **THEN** el sistema rechaza la configuración con un mensaje claro

### Requirement: REQ-DEP-02 Ejecución local en Ubuntu
El proyecto SHALL poder instalarse y ejecutarse localmente en Ubuntu con Python 3.12 o superior mediante dependencias declaradas en `requirements.txt` y configuración de herramientas en `pyproject.toml`. El sistema SHALL poder iniciar la interfaz Gradio con `python app.py` y SHALL funcionar sin credenciales para las pruebas que usan dobles locales.

#### Scenario: Instalación local
- **WHEN** un desarrollador crea un entorno virtual en Ubuntu, instala `requirements.txt` y ejecuta las pruebas
- **THEN** la suite de pruebas sin credenciales externas finaliza correctamente

#### Scenario: Arranque local de la interfaz
- **WHEN** el desarrollador ejecuta `python app.py` con la configuración mínima
- **THEN** la interfaz Gradio arranca y muestra los controles de ATLAS Research Agent

### Requirement: REQ-DEP-03 Despliegue en Hugging Face Spaces con CPU gratuito
El repositorio SHALL estar preparado para publicarse como Hugging Face Space con SDK Gradio, hardware CPU gratuito, Python 3.12 o superior y `hf_oauth: true` en los metadatos del README. La aplicación SHALL obtener las credenciales exclusivamente de Hugging Face Secrets, SHALL detectar `SPACE_ID` para construir la URL del código y SHALL NOT aprovisionar infraestructura de pago ni habilitar recursos facturables sin autorización expresa.

#### Scenario: Space con secretos configurados
- **WHEN** el Space arranca en CPU gratuito con los secretos necesarios definidos en la configuración del Space
- **THEN** la aplicación inicia sin pedir claves por la interfaz y muestra el modelo configurado

#### Scenario: Space sin secreto de modelo
- **WHEN** el Space arranca sin la credencial necesaria del proveedor
- **THEN** la interfaz muestra un estado de configuración incompleta comprensible y no falla de forma silenciosa ni expone valores sensibles

#### Scenario: Sin infraestructura de pago
- **WHEN** se revisan los archivos de despliegue y configuración del Space
- **THEN** no se declara hardware de pago ni servicios externos facturables y cualquier proveedor externo se usa solo mediante API configurable por el operador

### Requirement: REQ-DEP-04 Controles de calidad automatizados
El proyecto SHALL declarar y ejecutar controles de calidad con `pytest`, `ruff` y `mypy` sobre el código fuente y las pruebas. Las pruebas unitarias, de integración, de contrato, de herramientas, de normalización, de seguridad, de errores de conectividad, de recuperación de ejecuciones, de archivos y de prompt injection SHALL poder ejecutarse sin consumir la API oficial ni servicios externos de pago.

#### Scenario: Ejecución de la suite
- **WHEN** se ejecuta la suite de pruebas con la configuración de pruebas
- **THEN** todas las categorías de pruebas declaradas se ejecutan y el resultado global es correcto

#### Scenario: Análisis estático y estilo
- **WHEN** se ejecutan `ruff check` y `mypy` sobre `src` y `app.py`
- **THEN** no se reportan errores bloqueantes según la configuración del proyecto

#### Scenario: Pruebas sin red
- **WHEN** la suite se ejecuta en un entorno sin acceso a la API oficial ni a proveedores externos
- **THEN** las pruebas usan dobles locales y no realizan peticiones externas reales
