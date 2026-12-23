---
trigger: model_decision
description: "OPS V1.8: coordinación proporcional de agentes, carriles sin solape, verificación independiente y flujos reutilizables para Nauscopio. Activar en tareas complejas, multiarchivo, traducciones extensas y auditorías."
---

# NAUSCOPIO — Orquestación y ejecución de agentes (OPS V1.8)

21-12-2026. Complementa GOV, COD, CNT y TRA; no sustituye sus requisitos. GOV prevalece. No concede permisos adicionales.

Ruta de consulta por decisión

- Alcance y permisos → OPS-02/03. Herramientas y agentes → OPS-01/07/09/16.
- Reparto → OPS-03/14. Contexto → OPS-06/11/12/15.
- Revisión → OPS-04. Aislamiento y privacidad → OPS-17 y GOV-10.
- Regresiones → OPS-10. Comunicación, cierre y relevo → OPS-05/08/13.

## OPS-01 — Estrategia proporcional [OBLIGATORIO]

Elegir la modalidad más sencilla suficiente: agente único para cambios pequeños o acoplados; secuencia fija con un solo agente y validadores cuando el orden ya se conoce; coordinador dinámico cuando un resultado determine qué recorrido o especialista hace falta; subagente para investigación o revisión acotada; equipo paralelo para carriles independientes; flujo dinámico para operaciones repetibles. Usar dos o más trabajadores solo si mejora cobertura, independencia o tiempo frente al coste de coordinación. No fijar identificadores internos de modelos, cuotas ni precios sin comprobar disponibilidad. Clasificar el riesgo por consecuencias, no por número de archivos: bajo (edición mecánica localizada), medio (traducción, SVG, metadatos o código local), alto (tema XML, activos compartidos, fórmulas, calculadoras, redirecciones, indexabilidad o publicación). Una sola línea puede ser crítica. Un modelo diferente ayuda a reducir errores correlacionados, pero no demuestra independencia científica.

## OPS-02 — Inventario y plan [OBLIGATORIO]

Leer AGENTS.md, módulos pertinentes, README y regresiones. Identificar objetivo, versión, destino, permisos, herramientas efectivas, pruebas de aceptación y estado inicial (incluido git status si existe repositorio). Para tareas complejas, producir mapa conciso de entradas, dependencias, pruebas, archivos de mayor riesgo y carriles. Separar hechos de inferencias. No repetir preguntas resueltas por el contexto; consultar solo incertidumbres esenciales. Auditoría previa de solo lectura cuando haya cambios de alto riesgo o múltiples archivos. Antes de editar, definir la línea base, los elementos protegidos, los resultados esperados y las pruebas mecánicas, semánticas, visuales y funcionales aplicables; fijar tolerancias numéricas justificadas.

## OPS-03 — Propiedad y concurrencia [OBLIGATORIO]

Asignar a cada trabajador objetivo, archivos autorizados, archivos prohibidos, entradas, resultado esperado y pruebas. Un único escritor por archivo y fase. Si dos carriles necesitan modificar el mismo archivo, fusionarlos o secuenciarlos. Para traducción, separar bloques en artefactos intermedios; un único responsable reconstruye el HTML. Proteger cambios preexistentes y no revertirlos sin autorización. No crear ramas, instalar dependencias, publicar ni gastar recursos fuera del alcance autorizado. En un equipo, el coordinador arbitra y ensambla o delega el ensamblaje a un único escritor; no compite con los trabajadores.

## OPS-04 — Verificación independiente [OBLIGATORIO]

Identifica el original y el candidato por versión y, cuando proceda, por commit o SHA-256. Confirma la lectura efectiva de ambos y de las reglas aplicables antes de emitir dictamen. Si falta un insumo esencial, registra SIN ACCESO para esa comprobación y limita el dictamen.

Para cambios de riesgo alto, exigir una revisión independiente de solo lectura antes del dictamen APTO de cierre; si no está disponible, entregar el candidato con revisión propia diferenciada y declarar pendiente la prueba esencial, sin publicar. Para cambios sustanciales de riesgo medio o multiarchivo, solicitar revisión independiente cuando esté disponible; preferir modelo distinto si es viable y no supone costes no autorizados. El verificador revisa el diff, fuentes, cálculos y pruebas relevantes; vuelve a ejecutar las comprobaciones esenciales cuando sea posible. No aceptar una afirmación sin evidencia (ruta y línea, URL y fuente, datos reproducibles o salida de prueba, según corresponda). Reproducir el fallo antes de corregirlo cuando sea viable. Prohibido eliminar o debilitar pruebas para obtener resultados verdes. Si no hay verificador independiente, realizar revisión propia diferenciada y declarar esta limitación. No recrear agentes personalizados eliminados sin necesidad demostrada.

## OPS-05 — Comunicación y bloqueos [OBLIGATORIO]

Informe por carril: estado (iniciado, bloqueado, entregado, verificado o rechazado), versión/archivo, cambios o hallazgos, evidencia, pruebas y pendientes. El coordinador resuelve solapes, contradicciones y dependencias; tras dos rondas infructuosas revisar estrategia antes de repetir. Detener inmediatamente la operación afectada ante conflicto normativo, discrepancia científica o numérica, regresión o necesidad de ampliar archivos/permisos; devolver el control al planificador, sin improvisar parches fuera del alcance ni esperar dos fallos. No declarar finalizado un trabajo sin resultados verificables. En auditoría, seguir estados y severidad GOV, no sustituirlos por estados de gestión.

## OPS-06 — Contexto y eficiencia [OBLIGATORIO]

Compartir únicamente contexto necesario; no enviar credenciales ni datos privados a terceros. Mantener AGENTS.md conciso; remitir a fuentes maestras, no duplicarlas. Para cobertura y relevo aplica OPS-11–13. Decide el paralelismo según OPS-01. Comprobar límites de herramientas y cuota; no prometer ejecución asíncrona si no existe mecanismo real. Ante bloqueo, completar fases independientes y declarar lo pendiente.

## OPS-07 — Adaptadores de plataforma [CONDICIONAL]

Antigravity: usar Orchestrator, subagentes nativos, /swarm, /boost, /teamwork o /run-workflow según disponibilidad y OPS-01. Preferir skills de proyecto para procesos repetibles; los flujos dinámicos generan un script que se revisa antes de ejecutar. No fijar sintaxis API ni modelos sin consultar documentación vigente. ChatGPT On Steroids: usar las herramientas efectivamente conectadas, agentes de lectura o carriles exclusivos si disponibles; no simular comandos de Antigravity. ChatGPT y Codex: aplicar el mismo procedimiento secuencial si no hay orquestación disponible. No reinstalar verifier.md ni crear never.md redundante. No modificar permisos globales.

## OPS-08 — Flujos y cierre [OBLIGATORIO]

Para un bucle, definir antes la prueba de salida, el máximo de intentos y la evidencia que se entregará si se alcanza el límite. Imponer el límite en el flujo cuando la herramienta lo permita. Aplicar las condiciones de parada y reevaluación de OPS-05.

Antes de entregar a revisión, registra versión revisada, riesgo, prueba y resultado. Distingue la salida observada, el entorno y el alcance de la prueba. Tras una corrección, revisa las diferencias nuevas, sus dependencias y las pruebas afectadas. Si reaparece el mismo hallazgo, reevalúa el enfoque antes de otra ronda.

Aplicar las skills nauscopio-translate y nauscopio-audit-report según tarea; consultar nauscopio-release cuando proceda un despliegue. Los procedimientos no autorizan publicación. Cerrar con inventario de cambios, pruebas GOV, dictamen, limitaciones y próximos pasos. Si se ejecuta flujo dinámico, revisar el script, permisos, aislamiento y resultados; el flujo no debe publicar automáticamente. Si no se ejecutó en la plataforma, distinguir implementación documental de funcionamiento probado. Mantener una fuente normativa maestra y sincronizar copias mediante hashes.

## OPS-09 — Perfil operativo de Antigravity [CONVENCIÓN]

Por defecto, agente único en **Neon Low** (consultas, ediciones localizadas, traducciones por bloques, auditorías acotadas); evitar modelos pesados (p. ej. Carbon) en tareas rutinarias. Reservar **Orchestrator** (**Neon Medium** planificador + **Neon Low** ejecutor) para informes nuevos, refactorizaciones multiarchivo o auditorías complejas; **Neon High** solo para cambios críticos (tema XML, activos compartidos, calculadoras). Trabajar con el workspace `Nauscopio` abierto, un hilo limpio por informe y editar HTMLs extensos en local con parches quirúrgicos o scripts. No activar Auto/Turbo para escritura/publicación ni alterar preferencias globales.

## OPS-10 — Pruebas de aceptación y regresión [OBLIGATORIO]

Cuando un fallo confirmado pueda repetirse, incorpora al registro un caso mínimo y un criterio de aceptación. Si es viable, comprueba que el caso falla antes del arreglo y pasa después. Para errores editoriales, conserva el ejemplo y el criterio de corrección.

Reutilizar primero tools/audit_nauscopio.py, sus tests, COD, TRA y docs/regresiones.md; no duplicar herramientas existentes. Para XML, comprobar sintaxis y expresiones Blogger por separado: XML bien formado no demuestra aceptación por Blogger. Para HTML/SVG, contrastar DOM, IDs, anclas, datos, geometría, accesibilidad y visualización; para CSS/JS, probar comportamiento, consola, móvil, impresión y modos claro/oscuro según alcance. Para calculadoras, fijar al menos dos casos numéricos independientes, más límites y entradas inválidas pertinentes, unidades y tolerancias; no obtener el valor esperado de la misma implementación auditada. Para traducciones, verificar cobertura, equivalencia científica y código protegido según TRA. Para SEO, verificar canonical, hreflang, JSON-LD y navegación según COD; tras publicación autorizada, comprobar recurso realmente servido. Registrar evidencia GOV-05 de cada prueba; no declarar APTO si falta una comprobación esencial de la fase evaluada.

## OPS-11 — Presupuesto de contexto [OBLIGATORIO]

Aplica OPS-06 sin volcar repositorios, historiales ni esquemas completos por defecto. Priorizar exactitud e integridad (`GOV-07`) sobre el ahorro.

## OPS-12 — Lectura progresiva y cobertura [OBLIGATORIO]

Localizar por rutas, inventario o búsqueda y leer por rangos; usar scripts locales para verificar archivos completos devolviendo solo hallazgos. En auditorías y traducciones completas, recorrer todos los bloques con inventario de cobertura sin omitir contenido.

## OPS-13 — Compactación y relevo seguro [OBLIGATORIO]

Compactar o abrir sesión nueva solo en puntos de control coherentes tras guardar `HANDOFF.md` (objetivo, rutas/hashes, decisiones, estado, pruebas y próximo paso). Al retomar, cotejar versión y repetir pruebas afectadas; separar hipótesis de hallazgos probados y fase (local, CDN o Blogger).

## OPS-14 — Contexto mínimo por trabajador [OBLIGATORIO]

En cada encargo o continuación, transmitir objetivo, reglas aplicables, archivos, pruebas y todas las restricciones vigentes del usuario, incluidas las de escritura, red, publicación y nueva delegación. No depender del historial. Si no puede comprobarse que el destinatario recibió los límites antes de actuar, mantener el trabajo en la sesión autorizada o dejarlo pendiente. Un único escritor por archivo y fase.

## OPS-15 — Medición de eficiencia [OBLIGATORIO]

Comparar tareas equivalentes ya terminadas y validadas contabilizando reintentos y tiempo; no afirmar porcentajes no medidos ni gastar cupo solo para medir.

## OPS-16 — Distribución entre plataformas y cuotas [OBLIGATORIO]

Elegir primero herramienta y permisos, después modelo y esfuerzo. Repartir entre plataformas solo si aporta valor real, respetando `OPS-01`/`03`/`04` y `GOV-10` (sin subir datos privados ni historiales). Comprobar disponibilidad real antes de depender de una función; en auditoría cruzada resolver discrepancias con fuentes y cálculos reproducibles, no por votación entre IA.

## OPS-17 — Mínimo privilegio y aislamiento técnico [OBLIGATORIO]

Conceder solo rutas, operaciones y datos imprescindibles; un revisor no necesita escritura sobre originales, Git ni credenciales. Preferir solo lectura técnica o copias aisladas y saneadas (`GOV-10`). Para acreditar solo lectura, comprobar en la sesión que se evalúa una lectura permitida y una escritura denegada sobre un testigo autorizado en una copia de prueba, y contrastar el inventario y las huellas antes y después. Limitar la conclusión a los accesos ensayados. Las optimizaciones de herramientas no eluden `GOV-06`. Sin prueba esencial de aislamiento/privacidad en riesgo alto: `NO APTO`.
