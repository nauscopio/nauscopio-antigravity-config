---
name: nauscopio-audit-report
description: Auditar informes Nauscopio con carriles científico, técnico y editorial, revisión independiente y dictamen GOV. Activar al revisar informes o versiones espejo.
---

# Flujo de auditoría Nauscopio

Leer AGENTS.md y GOV/COD/CNT/TRA/OPS. Consultar README y docs/regresiones.md. Por defecto, solo lectura; corregir requiere alcance autorizado y publicar requiere autorización específica.

1. Delimitar: identificar versión, archivos completos, URL, espejo, activos y herramientas. Registrar estado inicial y pruebas de aceptación. No asumir que candidato local es producción.
2. Inventario: mapa de secciones, fuentes, cálculos, tablas, SVG, metadatos y controles; archivos de riesgo, dependencias y carriles. Confirmar que no faltan partes del informe.
3. Auditoría en carriles independientes (o secuenciales):
   - Científico CNT: contrastar fuentes primarias y mediciones, recalcular cifras desde entradas, revisar hipótesis, unidades, incertidumbre y niveles de evidencia.
   - Técnico COD: comprobar HTML/DOM, CSS, JS, SVG, IDs, anclas, accesibilidad, JSON-LD, enlaces, diseño adaptable, impresión y regresiones aplicables. Diferenciar análisis estático y ejecución real.
   - Editorial CNT/TRA: claridad a nivel bachillerato, redundancias, estructura, coherencia, referencias, equivalencia ES/EN/CAT, localización y glosario.
   - Privacidad GOV-10/REG-25: revisar fuente sin filtrar, anexos, metadatos, imágenes y descargas; no reproducir secretos en hallazgos.
   - Coherencia global (documento completo): en informes largos, hacer una pasada sobre el documento entero para detectar contradicciones entre secciones alejadas (resumen vs. tablas/anexos, términos definidos de una forma y usados de otra) y verificar cada indicio contra el texto original.
4. Consolidar hallazgos por regla, severidad GOV, tipo, evidencia, causa, impacto y corrección propuesta. Deduplicar; resolver contradicciones con evidencia y explicitar ND.
5. Si se autorizan correcciones, reproducir fallos cuando sea viable, asignar escritor exclusivo, preservar cambios previos, entregar candidato completo y repetir pruebas afectadas. No modificar fuentes globales fuera del alcance.
6. Revisión independiente según OPS-04/17: permisos mínimos y aislamiento técnico o copia aislada; distinguir limitaciones; cotejar hallazgos y repetir pruebas esenciales. Si no disponible, declarar revisión propia y limitación.
7. Dictamen GOV con versiones, alcance, pruebas ejecutadas/no ejecutadas, pendientes y resultado. No confundir generación, validación, indexación y publicación. Registrar además el recuento de indicios iniciales frente a defectos reales confirmados (falsos positivos descartados) para medir la eficacia real de la auditoría.

## Ejecución dinámica opcional

En Antigravity solicitar /run-workflow para carriles de lectura paralelos y consolidación secuencial; revisar script antes de aprobar. En ChatGPT On Steroids o Codex usar agentes disponibles o ejecución secuencial. No crear agente personalizado ni duplicar reglas. No publicar automáticamente.

Por comprobación registra versión, alcance, entorno, evidencia, estado GOV-05 y pendiente. Separa candidata local, GitHub, CDN y Blogger.
