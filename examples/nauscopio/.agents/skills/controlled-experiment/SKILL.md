---
name: controlled-experiment
description: >-
  Diseñar y evaluar mejoras medibles de configuraciones, agentes, herramientas,
  código o flujos de trabajo mediante experimentos acotados, pruebas comparables,
  criterios de aceptación previos y memoria de descartes. Usar cuando haya una
  hipótesis de mejora que merezca ser contrastada, no en cada tarea rutinaria.
---

# Experimentación controlada · V0.1.1

Skill de carga condicional, independiente de plataforma. Prevalecen las reglas del proyecto y el alcance autorizado. Invocarla no concede permisos adicionales (incluidos instalación, activación, cambios globales o publicación).

## 1. Decidir si merece la pena

- Identifica el problema observable, la utilidad esperada y el riesgo. Si un test determinista o una comprobación documental resuelve la duda, úsalo antes de gastar inferencia.
- Consulta solo las decisiones, descartes, regresiones y evidencias pertinentes. No repitas un ensayo cerrado salvo que exista una nueva hipótesis o se cumpla una condición de reapertura documentada.
- Reutiliza las directivas y la plantilla del proyecto si existen; si no hay plantilla equivalente, usa [la plantilla genérica](references/plantilla-experimento.md). No dupliques registros.

## 2. Diseñar antes de medir

- Identifica la referencia A, su versión y entorno; define una variante B con una sola diferencia experimental deliberada. Si no es posible aislarla, declara el conjunto de cambios y no atribuyas el efecto a uno de ellos.
- Fija funciones y datos protegidos, restricciones, métricas con unidades y denominadores, mejora mínima útil, tolerancias de regresión, repeticiones, orden, presupuesto total, timeout y condiciones de parada. No cambies el criterio tras conocer los resultados.
- Prepara copias separadas y saneadas, con un escritor autorizado por archivo y fase. Excluye del alcance originales, configuración activa, credenciales y material reservado. Separación no equivale a aislamiento técnico.

## 3. Preflight: demostrar que el ensayo es viable

- Verifica versiones, disponibilidad, entradas, mecanismo de cambio reversible, permisos efectivos y telemetría. Agota primero las comprobaciones sin inferencia que aporten evidencia suficiente.
- Comprueba que A y B difieren efectivamente en lo previsto y no solo en un archivo declarativo. Una opción configurada, un listado parcial o la afirmación del modelo no prueban su efecto.
- Cuando el ensayo exija aislamiento de solo lectura, demuestra en la sesión pertinente lectura positiva autorizada, escritura técnicamente denegada sobre un testigo autorizado en una copia de prueba e inventario/huellas estables antes y después. No intentes escribir en originales ni eludir una denegación. Si falta esta prueba esencial, no continúes.
- Si no se acredita el mecanismo o no se puede medir la variable, detén la fase afectada: el bloqueo no refuta la hipótesis. No amplíes permisos, debilites protecciones ni uses cambios globales como atajo.

## 4. Medir con un presupuesto acotado

- En mediciones variables, estima primero el ruido con A/A si aporta valor. Compara A y B contemporáneas con entradas y condiciones equivalentes; alterna o aleatoriza el orden de forma preestablecida. Registra dependencias, caché y factores no controlados. Repeticiones separadas no implican independencia estadística.
- Registra métricas por ejecución y por fase cuando existan; distingue tamaño de archivo, tokens, coste, latencia y calidad. No sumes contadores solapados; contabiliza diagnósticos, reintentos, fallos y consumos accidentales, separados del resultado experimental. Declara ND lo no observable.
- Ejecuta primero los casos dirigidos; reserva baterías amplias e inéditas para candidatas prometedoras cuando el riesgo lo requiera. Los casos públicos sirven para regresión, no acreditan ceguera. No reveles el solucionario ni datos reservados al agente evaluado.
- Conserva evidencia reproducible (versiones, entradas, salida real, huellas y cálculos según proceda). No fabriques pruebas ni elimines fallos del análisis. Respeta el presupuesto y detén ante riesgo, regresión crítica o falta de una prueba esencial; tras intentos infructuosos, aplica los límites y la reevaluación del proyecto.

## 5. Validar y decidir

La exactitud, integridad, funcionalidad y seguridad prevalecen sobre cualquier ahorro. Combina comprobaciones automáticas con revisión semántica, científica o funcional cuando proceda. No debilites pruebas ni compenses una regresión relevante con una mejora agregada.

| Resultado | Decisión |
| --- | --- |
| Mejora suficiente, evidencia válida y sin regresiones relevantes ni fallos críticos detectados en el alcance exigido | CANDIDATA: ampliar validación si procede; proponer adopción, no activarla automáticamente. |
| Comparación válida que no alcanza el umbral o revela una regresión | VARIANTE DESCARTADA: conservar A. |
| Impedimento técnico comprobado del mecanismo | BLOQUEO TÉCNICO: acotar versión, entorno y mecanismo; hipótesis de mejora no evaluada si no hubo comparación válida. |
| Evidencia insuficiente, interrupción o mediciones no comparables | INCONCLUSO: no atribuir mejora ni ausencia de efecto. |

Una muestra exploratoria no acredita causalidad ni eficacia general. Separa decisión experimental y dictamen de la fase. Exige revisión independiente de solo lectura según el riesgo; sin comprobación esencial, no adoptes. Propuesta, ejecución, validación y publicación son actos distintos.

## 6. Cerrar y conservar lo aprendido

Registra solo lo necesario en los registros equivalentes del proyecto (p. ej., `DECISIONS.md` para decisiones aceptadas, `graveyard.md` para descartes, bloqueos e inconclusos, y `regresiones.md` o tests para defectos reproducibles). Enlaza la evidencia original. Si falta un registro útil, propón su ubicación o créalo dentro del alcance autorizado.

Para un descarte, conserva ID/fecha, hipótesis, cambio y condiciones, resultado medido o evidencia de bloqueo, decisión, límites y condición de reapertura. El revisor propone cambios sin escribir el registro. Mantén evidencias locales; sanea copias autorizadas para compartir y excluye historiales, credenciales y datos reservados.

Entrega la versión evaluada, resultado, pruebas, incertidumbres, coste observado y siguiente acción concreta. No reabras el bucle automáticamente.
