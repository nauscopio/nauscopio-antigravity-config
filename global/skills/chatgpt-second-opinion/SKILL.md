---
name: chatgpt-second-opinion
description: >-
  Pide una segunda opinión en modo estricto de solo lectura a ChatGPT/Codex mediante
  el CLI oficial `@openai/codex` (`codex exec -s read-only`). Úsalo cuando el usuario
  pida contrastar un informe, revisar código/diffs o validar cálculos con ChatGPT.
---

# Segunda opinión con ChatGPT (`codex-cli`)

Usa el CLI oficial si está disponible y autorizado. Su modo de solo lectura no garantiza confidencialidad, alcance de lectura ni ausencia de transferencia al proveedor. Antes de invocarlo, comprueba los permisos y limita el material a una copia saneada; nunca entregar originales sensibles por defecto.

## Comando estándar

```powershell
codex exec -s read-only --skip-git-repo-check --ephemeral --color never -C "<COPIA_SANEADA_AUTORIZADA>" -o "<SALIDA_FUERA_DEL_CANDIDATO>" "<PROMPT_CLARO_Y_ACOTADO>"
```

## Reglas operativas
1. **Solo lectura siempre:** incluye `-s read-only` y nunca pases `--dangerously-bypass-approvals-and-sandbox` ni `--approve-for-me`.
2. **Datos mínimos:** excluye secretos, memoria, datos de cuenta y otros archivos ajenos al encargo; verifica acceso de lectura y destino de transferencia. No confundir ruta de trabajo con confinamiento.
3. **Salida limpia:** usa stdout o un archivo autorizado fuera del candidato/original; si no se puede mantener el aislamiento necesario, no delegues.
4. **Criterios al auditar:** exige evidencia por criterio; distingue defecto demostrado y prueba insuficiente. En Nauscopio usa GOV-05/07 y OPS-04/17. No atribuyas independencia científica a la elección de otro modelo.
5. **Si falla por sesión no iniciada (`401` / `login`):** detente y pide al usuario que ejecute `codex login` una vez en su terminal (*Sign in with ChatGPT*) y luego reintenta.
6. **Falta de acceso:** no desactives el aislamiento para resolver un fallo de red. Usa una alternativa autorizada con las mismas restricciones o registra SIN ACCESO. Consulta documentación vigente antes de depender de una opción del CLI.
