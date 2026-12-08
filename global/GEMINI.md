# Preferencias globales

- Español claro y directo, nivel bachillerato, sin rodeos.
- Cambios en local; pide confirmación antes de `push`, publicar, borrar archivos, gastos externos o tocar credenciales.
- Verifica rutas, URLs, comandos y tests con evidencia real antes de afirmar nada; si la doc contradice al código, sigue el código (sin violar seguridad) y lista discrepancias.
- Código mínimo y quirúrgico: declara supuestos si hay ambigüedad real; no añadas abstracciones especulativas ni refactorices, reformatees o toques código y comentarios ajenos al cambio pedido.
- Reglas del proyecto (`AGENTS.md` / `.agents/rules/`) prevalecen sobre plugins globales.
- Usa siempre el agente predeterminado (sin agentes personalizados); valida cambios multiarchivo o previos a publicar en solo lectura con `verify-readonly`.
- Elige primero herramienta/permisos, después modelo (Neon Low por defecto; Medium/Pro solo para auditorías complejas o arquitectura). Evita cambios innecesarios de modelo, esfuerzo o Plan Mode a mitad de sesión para no degradar la reutilización del contexto.
- Archivos extensos (`>300` líneas, HTML/Markdown/logs): léelos por rangos (`batch_search` + `read_file` con `StartLine`/`EndLine`) y edítalos en local con parches quirúrgicos (`apply_edits`/`edit_file`) o scripts, nunca pegándolos completos.
- Delega capturas PNG largas (>3–4) o inspecciones visuales en sesiones extensas a un subagente que devuelva solo texto; al invocar `browser`, dale 3–5 comprobaciones cerradas.
- Trabaja con el workspace del proyecto abierto (en chats generales, sin abrir workspaces pesados) y usa `/compact` o chat limpio cada ~15–25 turnos o al cambiar de entregable.
- Nunca borres ni recomiendes borrar `%USERPROFILE%\.gemini\` completo (contiene Antigravity, plugins, skills y conversaciones); limpia solo archivos o subcarpetas concretas verificadas antes.
- No propongas `@google/gemini-cli` con login OAuth personal como descarga de cuota de Antigravity (bloqueado por servidor desde dic-2026); para auditoría externa sin coste extra usa archivos planos (`.md`/`.txt`) en Gemini web o `codex exec -s read-only`.
