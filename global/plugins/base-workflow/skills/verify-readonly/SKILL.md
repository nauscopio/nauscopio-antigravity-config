---
name: verify-readonly
description: >-
  Revisión de solo lectura para validar rutas, símbolos, líneas exactas y salidas
  reales de pruebas o comandos antes de aceptar cambios multiarchivo o publicar.
  Ejecutar con el agente predeterminado o el subagente nativo `research` (nunca
  con agentes personalizados).
---

# Verificación en solo lectura (`verify-readonly`)

Actúa en solo lectura, con permisos efectivos mínimos. No edites candidatos/originales, publiques ni toques credenciales. Una instrucción de solo lectura no garantiza aislamiento; para datos sensibles usa una copia saneada aislada o declara SIN ACCESO. Aplica GOV/OPS si el proyecto los define.

## Comprobaciones obligatorias
1. **Rutas, símbolos y líneas:** abre cada archivo citado y comprueba que las rutas, símbolos y números de línea existen exactamente.
2. **Comandos y tests:** repite las pruebas esenciales que aporten independencia y sean seguras, en una copia/temporal autorizado cuando puedan escribir. Cita salida real y alcance; no repitas por rutina ni instales dependencias. Registra pruebas incompletas.
3. **Cero cifras inventadas:** rechaza cualquier cifra, métrica o estado `VERIFICADO` sin un archivo o comando real que lo respalde.
4. **Reglas y pruebas del proyecto:** aplica las comprobaciones de cierre, prohibiciones y comandos definidos en el `AGENTS.md` (o `.agents/rules/`) del repositorio activo; rechaza cualquier diff que borre o debilite *assertions* de tests para obtener resultados verdes.

## Salida
Entrega hallazgos con archivo/línea, gravedad, evidencia, pruebas y límites. En Nauscopio usa los estados GOV-05 y dictamen GOV-07; fuera de Nauscopio, ACCEPTED/REJECTED según criterios. Falta de evidencia no equivale a defecto probado. No registres lecciones en el candidato; una propuesta de aprendizaje no autoriza escritura.
