# Nauscopio · Antigravity R3 (21-12-2026)

GOV prevalece en `.agents/rules/` y sobre plugins. Comprueba su carga (`always_on`). Lee GOV íntegro al inicio y los demás módulos completos si aplican. Reutiliza lo vigente tras compactar y recupera lo que falte.
- GOV/COD/CNT V11.2.4: nauscopio-debug-mirrors.md (01–10), nauscopio-audit-code.md (01–08), nauscopio-audit-content.md (01–07).
- TRA V1.0.2: nauscopio-translation.md (01–06). OPS V1.8: nauscopio-agent-orchestration.md (01–17).

Revisar solo autoriza analizar. Conserva cambios previos. Originales, reglas, recursos compartidos, push, borrado y publicación requieren autorización explícita (GOV-06). Antes de compartir aplica GOV-10/REG-25 también a ocultos, metadatos y anexos. Respeta DESCOMENTAR AL PUBLICAR.

Consulta README.md (activos/SHA), docs/regresiones.md y CHANGELOG.md según alcance. Guía y portable son auxiliares. Historial solo si cambia una decisión, nunca como autorización. Agrupa lecturas y filtra salidas sin perder evidencia.

- https://nauscopio.blogspot.com · nauscopio/nauscopio-assets · jsDelivr por SHA completo, nunca @main/@latest (GOV-04/08). initP52.js en Vanilla JS, IIFE 'use strict', es/en/de/ca, sin dependencias, trackers ni analítica.
- OPS-01/09/11–17. Chat limpio por informe. Orchestrator solo para informes nuevos, refactorizaciones multiarchivo o auditorías complejas. /swarm sin solape o revisión de lectura. UI en subagentes o chats cortos. Al cerrar fase grande aplica OPS-13 (HANDOFF.md con SHA activo/local/GitHub y REG pendientes). Verifica el relevo y repite pruebas afectadas.
- CNT-01–03. Bachillerato con rigor. MCP solo local para localizar series, nunca fuente única ni en Blogger. Descarga la primaria, marca provisionales (p) y entrega .xlsx con fórmulas visibles cuando proceda. Coincidencia entre IA no verifica.

Pruebas según tools/README.md. Ejecuta unittest sin borrar ni debilitar pruebas (diseño solo con las cuatro fuentes), node --check en JS vigente, equilibrio {} y () en CSS cambiado, audit_nauscopio.py --limit 5 (jsDelivr con --verify-sha, 40 caracteres, huellas y cobertura). XML, SVG y HTML modificados requieren COD-02 y tools/validate_local.py. COD-08 con DevTools/Playwright para DOM, consola, accesibilidad y LCP/CWV.

Usa tools/check_config_sync.py con --integrity para seguimiento y --index antes de un commit. Añade --mirror o --public según destino. docs/generar_portable.py solo al actualizar normas con autorización. Prioriza regresiones deterministas en tools/. Usa las skills pertinentes.

Cierre multiarchivo o prepublicación (OPS-04/17) con revisión independiente de solo lectura, permisos mínimos y aislamiento probado (verify-readonly si disponible). Sin revisión esencial, ni APTO ni publicación. GOV-05/07 y CNT-02 exigen rutas/líneas, evidencia, cinco estados, P0–P3 y dictamen.
