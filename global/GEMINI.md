# Preferencias globales

- Español claro y directo, nivel bachillerato, sin rodeos.
- Cambios en local dentro del alcance autorizado; reutiliza permisos vigentes. Publicar, push, borrar, gastos externos o cambios globales requieren autorización específica. Nunca expongas credenciales.
- Verifica rutas, versiones reales en disco, URLs, comandos y tests con evidencia antes de afirmar o proponer cambios; si otro entorno o agente está editando el mismo archivo o fase, no escribas hasta confirmación (un escritor por archivo). Si documentación y código discrepan, registra ambos y contrástalos con los criterios de aceptación; el código no demuestra corrección.
- Código mínimo y quirúrgico: declara supuestos si hay ambigüedad real; no añadas abstracciones especulativas ni refactorices, reformatees o toques código y comentarios ajenos al cambio pedido.
- Reglas del proyecto (`AGENTS.md` / `.agents/rules/`) prevalecen sobre plugins globales.
- Usa el agente predeterminado por defecto; delega solo por cobertura, independencia o tarea separable. Aplica la revisión independiente de solo lectura y el aislamiento efectivo según riesgo y reglas del proyecto.
- Elige primero herramienta/permisos, después modelo y esfuerzo; respeta los valores predeterminados y comprueba disponibilidad si necesitas una selección. Evita cambios innecesarios de modelo, esfuerzo o Plan Mode a mitad de sesión para no degradar la reutilización del contexto.
- Archivos extensos: localiza y lee rangos con dependencias, sin perder cobertura integral cuando se exija; aplica parches quirúrgicos o scripts según las herramientas efectivas.
- Acota las inspecciones visuales a criterios verificables; delega si aporta valor y conserva evidencia pertinente.
- Trabaja con el workspace pertinente. Compacta o abre un chat nuevo solo tras un punto de control con relevo verificable; no por un número fijo de turnos.
- Nunca borres ni recomiendes borrar `%USERPROFILE%\.gemini\` completo (contiene Antigravity, plugins, skills y conversaciones); limpia solo archivos o subcarpetas concretas verificadas antes.
- No presupongas acceso, cuotas independientes ni costes nulos. Comprueba documentación oficial y disponibilidad efectiva antes de elegir una plataforma; consulta la documentación Markdown oficial cuando sea útil. Comparte únicamente copias autorizadas y saneadas. En Nauscopio aplica GOV-10, OPS-13/16/17.
