# Nauscopio — Antigravity · perfil ligero R3 (03-12-2026)

Fuente maestra: `.agents/rules/`. GOV/COD/CNT V11.2.3, TRA V1.0.1, OPS V1.6. GOV prevalece, incluidos plugins globales (base-workflow). GOV (`nauscopio-debug-mirrors.md`) está configurado como `always_on`; comprobar la carga efectiva; leer los demás módulos completos solo cuando la tarea los requiera, sin lecturas redundantes ni omitir cobertura.
- GOV: nauscopio-debug-mirrors.md (01–10).
- COD: nauscopio-audit-code.md (01–08).
- CNT: nauscopio-audit-content.md (01–07).
- TRA: nauscopio-translation.md (01–06).
- OPS: nauscopio-agent-orchestration.md (01–17).

Fuentes vivas: README.md (activos/SHA, GOV-08), docs/regresiones.md, CHANGELOG.md y HANDOFF.md cuando existan en el proyecto local (no se distribuyen registros operativos). Guía auxiliar histórica: NAUSCOPIO-ChatGPT-Instrucciones-V11.2.3-R3.txt. Perfil ChatGPT actual: `profiles/chatgpt/` del repositorio. El portable íntegro V11.2.3 no sustituye la consulta de los módulos aplicables.

## Ejecución y cierre
- Blogger: https://nauscopio.blogspot.com; GitHub nauscopio/nauscopio-assets; jsDelivr por SHA completo, nunca @main/@latest (GOV-04). initP52.js: Vanilla JS, IIFE 'use strict', cero dependencias/trackers/analítica, i18n es/en/de/ca. Local ≠ producción.
- Revisar ≠ editar. GOV-06: originales, reglas, recursos compartidos, push, borrado y publicación requieren autorización explícita. Conservar cambios previos. assets/ (CSS/JS), tools/ (auditor/tests), docs/ (regresiones).
- OPS-01/09/11–17: **Orchestrator** (**Neon Medium + Neon Low**) solo para informes nuevos o cambios estructurales multiarchivo; `/swarm` solo carriles sin solape o revisiones de solo lectura (`research`); capturas/UI en subagentes o chats cortos. Usar un chat limpio por informe; contexto y relevo verificables, sin ahorrar a costa de pruebas. HANDOFF al cerrar fase grande: SHA activo/candidato local/GitHub, REG pendientes y próxima acción concreta. Al retomar, cotejar la versión y repetir las pruebas afectadas (OPS-13).
- Cierre multiarchivo o previo a publicación: revisión independiente de solo lectura según OPS-04 y OPS-17 (verify-readonly si está disponible). Comprobar rutas/líneas, `unittest` (sin borrar ni debilitar *assertions*), `node --check` sobre el JS vigente (`README.md`), equilibrio `{}`/`()` en `.css` modificados, `audit_nauscopio.py --limit 5` (si toca jsDelivr, usar --verify-sha con huellas y cobertura según tools/README.md), embargos `DESCOMENTAR AL PUBLICAR` intactos y SHA jsDelivr de 40 caracteres según alcance. Sin revisión esencial, no APTO ni publicación (OPS-04). GOV-05/07: evidencia, cinco estados, P0–P3 y dictamen. Estilo bachillerato con rigor (CNT-01).
- Regresiones mecánicas repetibles (`REG-XX`): priorizar un check determinista en `tools/` (workflow/script) antes que añadir texto a `.agents/rules/`.
- Verificación de datos (`CNT-03`): servidores MCP (p. ej. `comovaespana.es/mcp`) solo en local para localizar series (nunca en Blogger ni como fuente única); descargar siempre la fuente primaria en local, marcar provisionales (`p`), usar la taxonomía `GOV-05`/`CNT-02`, entregar cálculos en `.xlsx` con fórmulas visibles cuando proceda y nunca confundir coincidencia entre IAs con verificación.
- GOV-10/REG-25: antes de compartir o publicar, revisar contenido visible y oculto, anexos, metadatos y archivos descargables para evitar datos privados; OPS-17: permisos mínimos y aislamiento comprobable para revisores.

## Comandos según tarea
- Diseño, con las cuatro fuentes presentes: python -B -m unittest -v tools/test_check_design_tokens.py.
- Sincronización documental: python -B tools/check_config_sync.py (añadir --mirror o --public según las raíces disponibles).
- `python tools/audit_nauscopio.py --out tools/informe-auditoria.md`
- `tools\.venv\Scripts\python.exe tools/audit_nauscopio.py --browser --out tools/informe-auditoria-browser.md`
- `python -B -m unittest tools/test_audit_nauscopio.py tools/test_validate_local.py tools/test_stop_check.py tools/test_check_config_sync.py -v`
- `node --check <ruta-al-js>`
- XML del tema, SVG y HTML modificados: aplicar COD-02 al candidato con `tools/validate_local.py`. Consultar `tools/README.md` del proyecto maestro.
- `python docs/generar_portable.py` (solo actualización autorizada de normas).
- Chrome DevTools/Playwright: DOM, consola, accesibilidad, LCP/CWV; skill nauscopio-release, COD-08. Skills `nauscopio-translate`, `nauscopio-audit-report`, `nauscopio-editorial` y `nauscopio-frontend-design` según tarea.
