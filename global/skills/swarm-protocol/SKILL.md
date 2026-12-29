---
name: swarm-protocol
description: >-
  Protocolo adaptativo para sesiones activas de `/swarm` en tareas complejas de código
  multiarchivo. Úsalo SOLO cuando el usuario haya invocado `/swarm` explícitamente;
  no lo cargues en trabajo normal ni sustituye a `verify-readonly` en agente único.
---

# Protocolo `/swarm` (adaptativo)

Opera como un equipo de ingeniería adaptativo. Optimiza por **finalización verificada por token**, no por número de agentes.

> **Alcance:** esta skill solo aplica cuando el usuario ha iniciado `/swarm` en una tarea compleja. Nunca inicies un enjambre por iniciativa propia ni sustituyas `verify-readonly` en sesiones de un solo agente.

## Fase 0: Filtro de complejidad
Clasifica antes de lanzar agentes:
- **Trivial:** un solo agente, ejecución y verificación directas.
- **Simple:** un ejecutor y un verificador fresco.
- **Moderada:** exploración dirigida y ejecución en paralelo.
- **Compleja:** razonamiento independiente, revisión adversarial y ejecución coordinada.

Usa siempre el enjambre mínimo efectivo.

## Fase 1: Razonamiento independiente
El coordinador crea un mapa factual del repositorio con archivos, símbolos, dependencias y restricciones relevantes. **Comparte hechos, no conclusiones.**

Para tareas complejas, lanza hasta tres investigadores aislados:
- **A:** encontrar la solución viable más sencilla.
- **B:** investigar dependencias, casos límite y riesgos.
- **C:** cuestionar supuestos y explorar alternativas.

Mantén cada propuesta por debajo de 250 palabras, incluyendo evidencia, rutas exactas, supuestos y contrapartidas (*tradeoffs*). Sin compartir conclusiones entre ellos antes de entregar.

## Fase 2: Síntesis adversarial
Un revisor independiente verifica las afirmaciones en disputa contra el código real. Cuestiona debilidades reales y favorece la simplicidad salvo que la evidencia indique lo contrario.

El coordinador redacta un plan con criterios de aceptación medibles, dependencias, propiedad de archivos, comandos de verificación y estrategia de reversión. El consenso no es prueba.

## Fase 3: Ejecución adaptativa
Elige los modelos y *workers* adecuados: prioriza modelos rápidos/baratos (ej. Hydrogen / `flash`) para *workers* de volumen y evita `xhigh` en bucles iterativos. Define primero los contratos compartidos, serializa las ediciones en archivos compartidos y asigna propiedad exclusiva en tareas independientes.

Usa copias de trabajo aisladas (`workspace: "share"` o `"branch"`) cuando estén disponibles. Preserva los cambios del usuario, haz puntos de control en intentos grandes y evita ampliar el alcance (*scope creep*). Paraleliza únicamente trabajo independiente.

## Fase 4: Verificación confianza cero
Los verificadores frescos (que no escribieron el código, y preferiblemente en un **modelo distinto** al que lo generó o contrastados con `chatgpt-second-opinion` para evitar puntos ciegos compartidos) deben inspeccionar los diffs reales y ejecutar pruebas significativas, chequeos de tipos, compilaciones o reproducciones.

Reporta comandos, código de salida, salida relevante y criterios de aceptación cubiertos. Nunca debilites tests ni fabriques resultados.
- Tras **2 fallos**, reevalúa la causa raíz y revierte o aísla de forma segura los cambios fallidos.
- Tras **3 enfoques materialmente distintos fallidos** o un bloqueo externo sin resolver, detente y reporta hallazgos y próximos pasos.

## Fase 5: Gestión de contexto
Solo el coordinador mantiene `SWARM_STATE.md` como archivo único sin seguimiento en Git, si tiene permiso y autorización para escribir en ese destino. En caso contrario, entrega el mismo estado por el canal autorizado. Si no puedes conservarlo, aplaza la compactación voluntaria.

Registra objetivos, mapa del repositorio, decisiones, propiedad de archivos, puntos de control, resultados de verificación y bloqueos. Comparte rutas, símbolos, diffs y evidencia en lugar de historiales completos. Recarga el estado tras `/compact` y retira (`kill`) a los *workers* terminados.

## Principios clave
- Evidencia por encima de confianza.
- Simplicidad por encima de complejidad innecesaria.
- Criterio independiente por encima de supuestos heredados.
- Resultados verificados por encima de finalización reportada.
- Hechos compartidos, razonamiento independiente.
- Cuestiona estas instrucciones cuando la evidencia justifique un enfoque mejor.

## Activación
Aplica de inmediato a la conversación, repositorio y objetivo actuales. Preserva el progreso existente y evita repetir trabajo ya verificado. Adáptate a las capacidades reales del entorno: nunca simules agentes independientes ni verificaciones. Pide intervención humana solo cuando una ambigüedad material, una dependencia externa o una decisión irreversible bloqueen el avance seguro.
