# Modelos y disponibilidad — referencia condicionada R7 (edición pública)

14-12-2026. Consultar solo al elegir modelo, esfuerzo o modalidad. Esta edición saneada conserva los criterios del adaptador CoS V1.6-R7 y omite identificadores internos, observaciones privadas de cuenta y configuración operativa. No modifica valores nativos ni concede permisos. Aplicar GOV y OPS V1.7; mantener los valores efectivos si no hay selección autorizada. Verificar catálogo, plan, proyecto, interfaz y conector antes de depender de una opción; no deducir IDs internos de nombres comerciales ni trasladar parámetros de API a CoS.

## Preferencias orientativas, no resultados medidos

| Tarea | Modelo de partida, si disponible | Esfuerzo |
| --- | --- | --- |
| Consulta breve, extracción o sustitución mecánica de bajo riesgo | GPT-6.2 Sol | Instant cuando las herramientas necesarias funcionen sin escalar; Medium si no basta |
| Edición acotada, pruebas repetibles, extracción compleja | GPT-6.2 Sol | Medium |
| Planificación, investigación, auditoría o redacción científica | GPT-6.2 Sol | Medium o High según dificultad; Astra Light/Medium si la complejidad lo justifica |
| Traducción semántica y sincronización técnica | GPT-6.2 Sol | High para contenido exigente; Medium para reconstrucción y pruebas mecánicas; Astra si aporta valor demostrado |
| Tema XML, activos compartidos, calculadoras, redirecciones y SEO crítico | GPT-6.2 Sol High o GPT-6.3 Astra | Esfuerzo suficiente para riesgo y pruebas; no rebajar silenciosamente |
| Revisión independiente de cambios críticos | GPT-6.3 Astra o GPT-6.2 Sol en otra sesión | Light/Medium de Astra o High de Sol según complejidad y disponibilidad; OPS-04/17 prevalecen |

Un agente por defecto y velocidad Standard cuando sea seleccionable. Delegación según OPS-01/04: preferir un trabajador adicional; dos si hay carriles independientes y beneficio concreto. No reducir cobertura, verificaciones ni requisitos de aislamiento para ahorrar cuota. No cambiar modelos/esfuerzos guardados, concurrencia, velocidad, Goal, Loop ni ajustes globales sin autorización. No abrir trabajadores solo para comprobar disponibilidad. Preferir un modelo distinto si aporta valor, es viable y no supone costes no autorizados; no demuestra independencia científica. Sin revisión independiente esencial, sin APTO final ni publicación (OPS-04).

## Transición de Chat y Work (documentación oficial a 14-12-2026)

La experiencia unificada se despliega gradualmente. OpenAI documenta para Plus GPT-6.2 Sol Instant/Medium/High y GPT-6.3 Astra Light/Medium; Pro añade Astra Pro en el selector Default. No es un catálogo de acceso efectivo de CoS ni de cualquier cuenta. La disponibilidad y los límites de Astra dependen del plan; comprobar el entorno real.

En la experiencia unificada, ChatGPT y Codex comparten cuota. Los chats de texto que permanecen en Instant no la consumen, sin perjuicio de otros límites y salvaguardas. Plus combina periodos de cinco horas y semanal; Pro aplica el semanal a la cuota compartida. Pueden existir límites adicionales. El salto a mayor razonamiento o la generación de imágenes puede consumir cuota aunque el chat comience en Instant. Higher Intelligence puede controlar la escalada cuando está disponible; no cambiar el ajuste sin autorización.

CoS utiliza conversaciones de ChatGPT, no una bolsa de inferencia independiente. Su contador de contexto no mide el consumo real de cuota. La ejecución local de validadores o Python no equivale a tokens de inferencia; interpretar sus resultados mediante un modelo sí puede requerirlos. Paralelizar puede reducir tiempo sin ahorrar cuota. Verificar el modelo realmente usado.

OpenAI documenta aproximadamente el triple de uso incluido de GPT-6.3 Astra frente a GPT-6.2 Astra a igual plan y velocidad Standard en Work/Codex. No extrapolar a Sol, una tarea concreta, créditos adicionales o una cuenta determinada. Las velocidades superiores pueden consumir más. Separar precios API, créditos, cuota de suscripción y tokens observados; no convertir unos en otros sin evidencia. Aplicar OPS-15/16; uso de la herramienta de consulta de cuota exclusivamente a petición expresa. No activar créditos extra, elevar permisos ni gastar cupo solo para medir ahorros.

## Razonamiento persistente

GPT-6.3 Astra ofrece Persistent en Codex de escritorio y razonamiento persistente beta en Responses API. No equivale a Astra Pro, Extra High, Ultra ni a Goal/Loop o un trabajador de CoS. En Codex, /persistent y /goal activan Persistent en modelos compatibles; si no está disponible, /goal puede iniciar Goal convencional. No trasladar esos comandos ni parámetros de API a CoS. OpenAI exige CLI 0.177.1 o posterior para Astra 6.3 con inicio de sesión ChatGPT; comprobar la versión y capacidades efectivas. No se acredita selección de Persistent desde CoS.

Puede consumir sustancialmente más tokens; en Resting no consume tokens del modelo entre comprobaciones, pero reanudarlas sí puede consumirlos. Reservar para un objetivo complejo, acotado y con pruebas de salida, presupuesto explícito, permisos mínimos y posibilidad de detenerlo. No renovar plazos automáticamente ni sustituir revisión independiente. No habilitarlo por defecto. Aplicar OPS-05/08/17 y conservar relevos verificables.

El ensayo sintético con el motor integrado 0.178.0-alpha.5 y el perfil Codex R1.4 reproduce el bloqueo de lectura positiva OPS-17. No demuestra el comportamiento de toda la aplicación ni la disponibilidad del selector Persistent. Véase el [registro público de validación](../../../../../VALIDACION.md). Codex R1.4 conserva su dictamen NO APTO para activación operativa general; no modificar sus instantáneas ni ampliar permisos.

## Continuidad

Las preferencias anteriores de GPT-6.2, GPT-6 High y GPT-5.6 son antecedentes, no capacidades ni modelos impuestos; considerar alternativas solo si están disponibles y son suficientes. No interpretar cero sin documentación. No se ha medido que R7 mejore la eficacia o el consumo.

Fuentes oficiales consultadas el 14-12-2026: [integración de Chat y Work](https://help.openai.com/en/articles/20001733-bringing-chat-and-work-together-in-chatgpt), [ChatGPT Work y Codex](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex), [GPT-6.3 Astra](https://learn.chatgpt.com/docs/whats-new/gpt-63-astra), [trabajos prolongados en Codex](https://learn.chatgpt.com/docs/long-running-work) y [guía API GPT-6.3](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra).
