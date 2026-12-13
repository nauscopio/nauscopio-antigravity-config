# Modelos y disponibilidad — referencia condicionada

Leer solo cuando la tarea requiera una selección de modelo o esfuerzo. Mantener valores predeterminados si no hay selección explícitamente autorizada; comprobar IDs y capacidades en la interfaz efectiva. Esta referencia conserva preferencias previas y observaciones históricas, no certifica disponibilidad ni impone cambios de configuración.

## Preferencias conservadas

Catálogo observado 01-12-2026: GPT-6.2 (gpt-6-2), GPT-6 (gpt-6), GPT-5.6 (gpt-5-6); none (Instant), medium, high. Ese catálogo es histórico y no acredita la disponibilidad actual. Extra High/Pro no se observaron entonces: no inventar IDs ni suponer niveles disponibles; comprobar la interfaz vigente si hace falta una selección explícitamente autorizada. Mantener los valores predeterminados en los demás casos.

| Tarea | Modelo preferido | Esfuerzo |
| --- | --- | --- |
| Consulta rápida o sustitución mecánica de bajo riesgo | GPT-6.2 | Instant (`none`) o Medium |
| Edición acotada, pruebas repetibles, extracción de datos | GPT-6.2 | Medium |
| Planificación, auditoría de solo lectura, investigación y redacción científica | GPT-6.2 | High |
| Traducción semántica y sincronización técnica | GPT-6.2 | High para contenido; Medium para reconstrucción y pruebas mecánicas |
| Tema XML, activos compartidos, calculadoras, redirecciones y SEO crítico | GPT-6.2 | High para planificación; Medium o High para ejecución según riesgo |
| Revisión independiente de cambios críticos | GPT-6 High o GPT-6.2 High en otro chat | High |

GPT-5.6 era una alternativa en aquel catálogo; usarla solo si sigue disponible y es suficiente; no asumir calidad o consumo. Otro chat/modelo reduce dependencia de contexto, no garantiza independencia científica; preferir modelo distinto si aporta valor. No degradar esfuerzo crítico silenciosamente. Sin revisión independiente esencial, candidato sin APTO final ni publicación (OPS-04).

## Observación histórica del entorno

El 01-12-2026 se observó multiAgent habilitado, máximo dos trabajadores, modelo/esfuerzo por defecto sin valor explícito y autoWorktrees desactivado. No presupone el estado de hoy. Respetar la configuración efectivamente disponible y autorizada; no cambiarla automáticamente ni interpretar cero sin documentación. No abrir trabajadores solo para comprobar disponibilidad de modelos.
