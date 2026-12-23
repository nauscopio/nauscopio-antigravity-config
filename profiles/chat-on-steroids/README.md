# Chat On Steroids — Nauscopio

**Núcleo V11.2.4 · TRA V1.0.2 · OPS V1.8 · 23 de diciembre de 2026.** Se mantienen el perfil R9 y el adaptador V1.6-R7. Para comprobar informes con REG-36 utiliza el motor de esta edición y sus dependencias locales.

Perfil R9 y adaptador V1.6-R7, sobre la edición saneada del 11-12-2026. R7 actualiza la política de modelos y consumo ante la integración de Chat y Work; no cambia los módulos maestros ni activa modalidades nativas. Véase [validación pública](../VALIDACION.md).

- [AGENTS.md](AGENTS.md): entrada específica de CoS; no usar simultáneamente el AGENTS de Antigravity.
- [Adaptador V1.6-R7](.agents/skills/nauscopio-on-steroids/SKILL.md) y cuatro referencias condicionadas: [continuidad](.agents/skills/nauscopio-on-steroids/references/continuidad-y-aislamiento.md), [modelos](.agents/skills/nauscopio-on-steroids/references/modelos-y-disponibilidad.md), [revisión](.agents/skills/nauscopio-on-steroids/references/revision-y-trabajadores.md) y [validación](.agents/skills/nauscopio-on-steroids/references/validacion-y-evidencias.md).
- [Herramientas](tools/README.md): adaptador del motor común y pruebas de integración.

## Instalación selectiva

1. Crea o elige la raíz del proyecto CoS autorizada, conserva copias de los archivos preexistentes y compara diferencias antes de reemplazarlos.
2. Usa AGENTS.md de este perfil. Copia de la carpeta [común](../../examples/nauscopio/README.md) los cinco módulos de `.agents/rules/`, las skills de edición editorial (con su registro), diseño frontend (con su referencia), traducción y auditoría, `DESIGN.md` y `docs/regresiones.md`. La skill release se usa solo si la tarea y la plataforma la requieren; no concede permiso de publicar. Las reglas y skills quedan en sus rutas correspondientes dentro de la raíz, no se cargan todas por defecto.
3. Copia la carpeta `.agents/skills/nauscopio-on-steroids/` de este perfil y, si vas a validar candidatos, su carpeta `tools/`. En una instalación separada, establece `NAUSCOPIO_MASTER` a la raíz del maestro autorizado; consulta [herramientas](tools/README.md). No sustituyas el motor maestro por el adaptador.
4. Si necesitas la guía web de ChatGPT, consulta [ChatGPT R9](../chatgpt/README.md) como entrada alternativa, no como duplicación del AGENTS de CoS. No traslades hooks, plugins ni permisos de Antigravity a CoS automáticamente.

Los comandos de validación pueden ejecutarse directamente desde este directorio dentro del repositorio completo, sin copiar archivos ni cambiar configuración global. La adaptación pública generaliza rutas, ejemplos y observaciones de modelos/cuenta; el motor y las reglas compartidas tienen una sola fuente. La presencia de un skill no demuestra su activación en un chat nuevo. No se incluye la memoria, el proyecto operativo ni su estado privado.
