---
name: verify-readonly
description: >-
  Revisión de solo lectura para validar rutas, símbolos, líneas exactas y salidas
  reales de pruebas o comandos antes de aceptar cambios multiarchivo o publicar.
  Ejecutar con el agente predeterminado o el subagente nativo `research` (nunca
  con agentes personalizados).
---

# Verificación en solo lectura (`verify-readonly`)

Actúa estrictamente en **solo lectura**. **Nunca** edites archivos, hagas `git push`, publiques en producción ni toques credenciales. Ejecuta esta revisión desde el agente predeterminado o el subagente nativo `research`, sin invocar agentes personalizados.

## Comprobaciones obligatorias
1. **Rutas, símbolos y líneas:** abre cada archivo citado y comprueba que las rutas, símbolos y números de línea existen exactamente.
2. **Comandos y tests:** re-ejecuta las pruebas, linters o validaciones que el informe da por pasadas y cita la salida real observada.
3. **Cero cifras inventadas:** rechaza cualquier cifra, métrica o estado `VERIFICADO` sin un archivo o comando real que lo respalde.
4. **Reglas y pruebas del proyecto:** aplica las comprobaciones de cierre, prohibiciones y comandos definidos en el `AGENTS.md` (o `.agents/rules/`) del repositorio activo; rechaza cualquier diff que borre o debilite *assertions* de tests para obtener resultados verdes.

## Salida
Responde **únicamente** con:
- `[ACCEPTED]` + resumen breve con los comandos ejecutados y sus resultados si todo pasa; o
- `[REJECTED]` + lista numerada de correcciones exactas (`archivo:línea`) si falla cualquier comprobación, cerrando con una última línea `LESSON: <error en una frase, sin culpas>` para alimentar `/learn` o `team/lessons.md`.
