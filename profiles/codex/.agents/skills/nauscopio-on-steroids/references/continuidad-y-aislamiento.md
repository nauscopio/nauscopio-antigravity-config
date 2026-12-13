# Continuidad y aislamiento en Chat On Steroids

Precisiones conservadas de la copia CoS de OPS V1.6 anterior a la actualización del 8 de diciembre de 2026. Consultar cuando haya lectura extensa, relevo, trabajadores, métricas, transferencias o revisión con aislamiento. Los cinco módulos de `.agents/rules/` son copias identificadas del maestro; este recurso explica su aplicación en CoS, no los sustituye ni concede permisos. Ante conflicto, prevalecen las instrucciones actuales del usuario y GOV.

## Índice

- OPS-11: contexto y caché.
- OPS-12: lectura y cobertura.
- OPS-13: relevo y recuperación de evidencias.
- OPS-14: contexto por trabajador.
- OPS-15: métricas y restricciones de consulta.
- OPS-16: transferencias entre plataformas.
- OPS-17: aislamiento y fallos parciales.

Las menciones a funciones de Antigravity describen ese entorno. En CoS usar únicamente herramientas y permisos realmente disponibles; para modelos y coordinación prevalece el adaptador de esta carpeta.

## OPS-11 — Presupuesto de contexto [OBLIGATORIO]

Antes de cargar información, identificar objetivo, riesgo, fuentes normativas vigentes, datos imprescindibles y herramientas necesarias. Mantener el contexto estable y conciso; no pegar repositorios, historiales o esquemas de herramientas completos por defecto. Preferir descubrimiento y carga diferida de herramientas cuando la plataforma lo permita; no inventar opciones de API ni desactivar herramientas necesarias. No rellenar artificialmente el contexto para alcanzar umbrales de caché. Los mecanismos y umbrales de Gemini API no se presuponen aplicables a Antigravity, ChatGPT o Codex. Mantener exactitud, integridad, funcionalidad, accesibilidad y demás prioridades GOV-07 por encima del ahorro.

## OPS-12 — Lectura progresiva y cobertura [OBLIGATORIO]

Localizar mediante rutas, inventario, búsqueda textual o estructura DOM; leer el bloque pertinente con contexto y dependencias; ampliar cuando la evidencia lo exija. En Antigravity preferir referencias @ruta si la interfaz las admite, comprobando qué contenido se carga realmente. En On Steroids usar read por rangos o búsqueda local con resultados acotados. Ejecutar verificaciones programáticas sobre el archivo completo cuando proceda, devolviendo solo resultados relevantes. Para auditorías integrales y traducciones completas, recorrer todos los bloques y mantener inventario de cobertura; nunca confundir lectura selectiva simultánea con omisión de contenido. Consultar las directivas completas aplicables y no sustituir la fuente original por un resumen cuando se requiera fidelidad.

## OPS-13 — Compactación y relevo seguro [OBLIGATORIO]

Compactar o iniciar sesión nueva solo en un punto de control coherente, cuando aporte valor. Antes, guardar HANDOFF.md o registro de relevo equivalente con objetivo, instrucciones explícitas, autorizaciones y exclusiones, versiones/rutas/hashes pertinentes, decisiones y razones, estado de archivos y producción, pruebas con evidencias, bloqueos y próximos pasos. En traducciones registrar bloques pendientes, traducidos y validados y la correspondencia con el original. Conservar artefactos y fuentes originales; comprobar tras el relevo que el encargo y las restricciones permanecen completos. En Antigravity usar /compact solo si está disponible y tras el punto de control; en On Steroids utilizar el mecanismo de relevo efectivo, sin simular comandos de otra plataforma. Si no puede conservarse el estado esencial, no compactar voluntariamente; ante límite inevitable, declarar el avance parcial y reconstruir desde fuentes verificables.

Al retomar una tarea, consultar las directivas vigentes y cotejar el relevo con los archivos actuales (ruta y versión, o commit/huella si procede). Si cambian el archivo, sus dependencias, el destino o el criterio de aceptación, repetir las pruebas que el cambio pueda afectar. Si no se puede cotejar la versión o recuperar la evidencia, registrar la prueba como pendiente para el candidato actual.

Registrar por separado las hipótesis y los hallazgos respaldados por pruebas. Para cada comprobación, indicar qué versión y fase cubre (candidato local, CDN o Blogger publicado), método, resultado y evidencia reproducible. Cerrar el relevo con el bloqueo, si existe, y la próxima acción concreta. Mantener el estado junto a la tarea en HANDOFF.md o equivalente.

## OPS-14 — Contexto mínimo por trabajador [OBLIGATORIO]

Enviar encargos autosuficientes: objetivo, reglas aplicables, archivos y versiones, límites de acceso, dependencias, pruebas esperadas y formato de entrega. No duplicar el historial completo ni compartir datos privados innecesarios. Preferir contextos independientes para carriles que no se solapen y un único escritor por archivo/fase. Un trabajador reutilizado debe comprobar la vigencia de su contexto; iniciar otro solo cuando sea necesario para independencia, cobertura o limpieza del contexto. Mantener registro de qué fuentes y bloques revisó cada trabajador; consolidar discrepancias antes del cierre. No presumir aislamiento técnico por usar un chat nuevo o una instrucción de solo lectura.

## OPS-15 — Medición de eficiencia [OBLIGATORIO]

Distinguir tokens de entrada, salida, razonamiento y caché cuando se informen, cupo de suscripción, créditos facturados y tiempo. Registrar métricas únicamente cuando estén disponibles y resulte útil, con fuente, fecha, unidad, modelo/esfuerzo, tarea, cobertura, resultados de pruebas y limitaciones. Comparar tareas equivalentes y contabilizar coordinación, reintentos y correcciones; no extrapolar benchmarks ni ejemplos hipotéticos a Nauscopio. No consultar consumo si la herramienta exige petición explícita y esta no existe. No gastar cupo solo para medir ahorros sin justificación; no afirmar porcentajes de ahorro no medidos. Ajustar la estrategia según calidad y regresiones, no solo volumen de tokens.

Ejemplo de comparación: aplicar la misma corrección ES–EN a dos copias de la misma versión. Mantener el modelo, su esfuerzo y las pruebas de aceptación. Comparar por tarea terminada y validada. Registrar tiempo, llamadas y reintentos, y tokens, créditos o cuota solo si están disponibles y por separado.

## OPS-16 — Distribución del trabajo entre plataformas y aprovechamiento de cuotas [OBLIGATORIO]

Distinguir modelo (sistema de IA), aplicación (interfaz), agente (ejecutor de tareas), herramienta (capacidad concreta) y permiso (autorización efectiva). Elegir primero la herramienta y los permisos necesarios, después el modelo y su esfuerzo. Una sola conversación puede bastar. Distribuir investigación, planificación, ejecución y revisión entre Gemini, Antigravity, ChatGPT, Chat On Steroids, Codex, Claude y otras IA solo cuando aporte valor, según capacidades, acceso, riesgo, límites y calidad observada. Usar investigación documental o Deep Research y equivalentes para trabajos extensos cuando aporten valor; NotebookLM/Gemini Notebook para conjuntos documentales cuando proceda. Reservar agentes con acceso a archivos y ejecución para edición, depuración y pruebas que lo requieran. No asignar plataformas rígidamente; aplicar OPS-01, OPS-03 y OPS-04, con un único escritor por archivo y fase.

Transferir objetivo, alcance, reglas, versión/ruta/rama/commit o hash pertinente, decisiones, permisos, pruebas y pendientes. Usar SPEC.md, DECISIONS.md y HANDOFF.md o equivalentes según complejidad; un mensaje autosuficiente o AGENTS.md breve puede bastar. Mantener una fuente maestra; comprobar versión efectiva y fecha de importación cuando proceda. No confundir importación de GitHub con sincronización automática, acceso local o autorización de escritura. No subir código privado solo para facilitar análisis ni transmitir historiales, memoria, credenciales o datos innecesarios. Comprobar qué recibe cada proveedor; una aplicación local no implica inferencia local. Antes de redistribuir archivos de terceros, comprobar autoría/licencia; excluir o resumir con referencias si no se acredita redistribución.

Antes de depender de una función, comprobar disponibilidad efectiva, cuenta, plan, región, herramientas, permisos y documentación vigente. No asumir acceso a Tasks, Deep Research, agentes, conectores o ejecución asíncrona por existir documentación pública. Distinguir suscripción, cuota, contexto, tokens, créditos adicionales y facturación de API. No presuponer cuotas independientes o compartidas, ahorros, porcentajes de consumo ni superioridad de modelos sin evidencia adecuada. No gastar para agotar cupos, fijar concurrencia por máximos comerciales, degradar pruebas esenciales ni activar créditos extra o elevar permisos sin autorización. Consultar métricas conforme a OPS-15 y a restricciones de la herramienta; en On Steroids no consultar usage salvo petición explícita sobre consumo o límites. Si falta acceso o cuota, utilizar una alternativa disponible o declarar la limitación; no simular trabajo asíncrono. No fijar cifras, precios, cupos, regiones o funciones comerciales cambiantes como invariantes.

En la auditoría cruzada, identificar la versión exacta, separar hipótesis de defectos demostrados y resolver discrepancias mediante fuentes, cálculos y pruebas reproducibles, no por votación entre IA. Un modelo diferente no constituye por sí solo evidencia independiente.


## OPS-17 — Mínimo privilegio y aislamiento técnico [OBLIGATORIO]

- Conceder a cada agente solo las rutas, operaciones y datos imprescindibles. Distinguir instrucción de solo lectura de restricción técnica; comprobar las capacidades efectivas. Un revisor no necesita permisos de escritura sobre originales, Git, configuraciones, credenciales ni publicación. Restringir herramientas y accesos de red según necesidad; no modificar permisos globales ni instalar mecanismos de seguridad sin autorización.
- Preferir acceso técnicamente restringido a solo lectura, con resultados y temporales fuera de los originales protegidos. Verificar la restricción, si es posible, con un archivo señuelo sin datos sensibles en un entorno de prueba equivalente; nunca probar escritura sobre el original. Si no puede imponerse, usar copias aisladas y saneadas, sin credenciales ni acceso de publicación; si tampoco se puede garantizar el aislamiento necesario, no delegar acceso a los originales sensibles. Registrar la limitación; no certificar solo lectura efectiva sin prueba. Comparar huellas/estado antes y después; la coincidencia no excluye escrituras transitorias ni transferencias de datos.
- Las optimizaciones de herramientas, ejecución directa, comandos agrupados y ediciones parciales no eluden GOV-06 ni la separación de fases. Si un lote falla parcialmente, detener la operación afectada, inventariar el estado/diff y corregir o restaurar solo dentro del alcance autorizado; no continuar sobre un candidato incoherente. No confiar en reglas escritas, hooks históricos o listas de permisos no comprobadas como barrera suficiente.
- Compartir con revisores o servicios externos solo la copia y evidencia necesarias, saneadas conforme a GOV-10. Registrar permisos, aislamiento y pruebas aplicables; riesgo alto sin revisión independiente o prueba esencial de aislamiento/privacidad: NO APTO para la fase afectada (OPS-04, GOV-07). No ampliar permisos para obtener un dictamen favorable.
