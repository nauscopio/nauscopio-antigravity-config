# Plantilla opcional de experimento controlado · V0.1.1

Solo para proyectos sin una plantilla equivalente. Completar lo pertinente al riesgo; una comprobación pequeña puede resolverse en pocas líneas. Preparar antes de medir; no copiar al contexto permanente.

## Pregunta y punto de partida

- ID / fecha / objetivo:
- Hipótesis comprobable y beneficio esperado:
- A (referencia: versiones, entorno, entradas, huellas o commit):
- B (única diferencia deliberada):
- Funciones, datos y permisos que deben conservarse; archivos/destinos autorizados:
- Decisiones y descartes previos pertinentes:

## Preflight y diseño

- Evidencia de que el mecanismo cambia realmente A frente a B:
- Reversibilidad, controles de permisos efectivos, integridad y aislamiento exigibles:
- Métrica principal (unidad, denominador y método de medida):
- Métricas secundarias y criterios de calidad/seguridad:
- Umbral útil y límites de regresión fijados antes de medir:
- Repeticiones, orden, control A/A si procede y criterio de variabilidad:
- Presupuesto máximo (intentos, tiempo, inferencias/coste si son pertinentes), timeout y parada:
- Pruebas comunes, casos reservados y revisión independiente exigible:

## Resultados y decisión

| Ejecución | Variante | Métrica principal | Calidad y seguridad | Tiempo/coste | Evidencia e incidencias |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

Para una métrica positiva que se quiere reducir, ahorro (%) = 100 × (1 − media B / media A), con media A mayor que cero y referencias comparables. Si la métrica aumenta cuando mejora, define otra fórmula antes del ensayo. Usa diferencias por pares y dispersión cuando proceda. No sumes métricas solapadas ni inventes valores ausentes.

- Cobertura, resultados de pruebas, costes de diagnóstico/reintento/incidentes:
- Limitaciones, incertidumbre y factores no controlados:
- Dictamen de aceptación de la fase (según las reglas del proyecto) y comprobaciones pendientes:
- Decisión experimental: CANDIDATA / VARIANTE DESCARTADA / BLOQUEO TÉCNICO / INCONCLUSO:
- Evidencia original, registro pertinente y condición de reapertura si no se adopta:
- Siguiente acción autorizada; promoción o publicación, si procede, se decide por separado.

## Registro mínimo de descartes (si no existe uno)

`ID · fecha · estado · hipótesis/cambio y entorno · resultado/evidencia · decisión y límites · condición de reapertura`

No es una prohibición permanente ni una lista de ideas aún no probadas.
