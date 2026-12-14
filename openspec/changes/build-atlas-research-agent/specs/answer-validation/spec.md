## Purpose

Define cómo el sistema obtiene respuestas compatibles con la comparación exacta (Exact Match) de la API oficial, respetando las restricciones de formato de cada pregunta y manteniendo las evidencias separadas de la respuesta enviada.

## ADDED Requirements

### Requirement: REQ-ANS-01 Cumplimiento del formato solicitado
El sistema SHALL identificar las restricciones de formato explícitas del enunciado antes de construir la respuesta final y SHALL comprobar la candidata contra ellas. Las restricciones comprobables incluyen, como mínimo: orden de los elementos, separadores solicitados, uso de singular o plural, unidades, precisión decimal, idioma, mayúsculas o minúsculas y formato de lista o de elección entre opciones. El validador SHALL informar de cada restricción incumplida de forma separada.

#### Scenario: Lista ordenada separada por comas
- **WHEN** la pregunta pide una lista separada por comas en un orden concreto y la respuesta candidata respeta orden, separador y número de elementos
- **THEN** el validador la acepta como conforme

#### Scenario: Orden incorrecto
- **WHEN** la pregunta pide ordenar elementos y la respuesta candidata los presenta en otro orden
- **THEN** el validador la rechaza indicando que el orden no cumple la restricción

#### Scenario: Precisión decimal solicitada
- **WHEN** la pregunta pide un número con dos decimales y la respuesta candidata tiene una precisión distinta
- **THEN** el validador lo detecta y lo comunica al agente para que corrija el formato

### Requirement: REQ-ANS-02 Preservación de Exact Match
El sistema SHALL aplicar únicamente transformaciones mínimas y seguras sobre la salida final: eliminar espacios en blanco al principio y al final y normalizar saltos de línea o espacios redundantes cuando no formen parte del formato pedido. El sistema SHALL NOT aplicar transformaciones genéricas como pasar a minúsculas, eliminar puntuación, quitar artículos, convertir números a palabras o cambiar unidades salvo que la pregunta lo exija explícitamente. Los ajustes aplicados SHALL quedar registrados en la traza de la tarea.

#### Scenario: Respuesta válida con mayúsculas y puntuación
- **WHEN** la pregunta no impone cambios de capitalización y la respuesta del agente es `PhD, 1998`
- **THEN** la respuesta registrada para envío conserva exactamente `PhD, 1998`

#### Scenario: Espacios exteriores
- **WHEN** el agente devuelve la respuesta rodeada de espacios o saltos de línea
- **THEN** el sistema elimina solo esos espacios exteriores y registra el ajuste realizado

#### Scenario: Respuesta numérica
- **WHEN** la pregunta pide un número y el agente devuelve una cifra sin unidades ni texto adicional
- **THEN** el sistema no altera su representación decimal ni la convierte a otro formato

### Requirement: REQ-ANS-03 Higiene de la respuesta final
El sistema SHALL rechazar como respuesta enviable cualquier salida que contenga explicaciones, citas, Markdown, texto introductorio, múltiples respuestas alternativas o el prefijo `FINAL ANSWER`. La respuesta enviable SHALL ser una cadena no vacía cuando la tarea se completa con éxito. Si la validación final falla tras el intento de recuperación, la tarea SHALL registrarse como fallida y no se SHALL enviar una respuesta inventada.

#### Scenario: Salida con prefijo prohibido
- **WHEN** la salida final del agente comienza por `FINAL ANSWER:`
- **THEN** el sistema no la acepta tal cual y aplica el control de higiene antes de decidir si es enviable

#### Scenario: Salida con explicación
- **WHEN** la salida contiene la respuesta correcta seguida de una explicación en varios párrafos
- **THEN** la validación final la rechaza como no conforme para envío y solicita una respuesta limpia

#### Scenario: Validación fallida tras recuperación
- **WHEN** el agente no produce una respuesta limpia después del intento de recuperación permitido
- **THEN** la tarea queda en estado fallido con el motivo registrado y la respuesta enviable queda vacía

### Requirement: REQ-ANS-04 Separación entre respuesta y evidencias
El sistema SHALL almacenar las evidencias de cada tarea (fuentes consultadas, URLs, fragmentos, herramientas usadas, observaciones relevantes y ajustes de formato) en un registro separado de la respuesta enviada. La respuesta incluida en el envío oficial SHALL contener únicamente la cadena de respuesta y nunca evidencias, citas o metadatos.

#### Scenario: Evidencia conservada sin contaminar el envío
- **WHEN** el agente resuelve una tarea usando dos páginas web y una hoja de cálculo
- **THEN** el registro de evidencias contiene las URLs y herramientas usadas y el objeto `submitted_answer` enviado contiene solo la respuesta final
