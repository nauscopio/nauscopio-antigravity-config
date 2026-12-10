---
name: chatgpt-second-opinion
description: >-
  Pide una segunda opinión en modo estricto de solo lectura a ChatGPT/Codex mediante
  el CLI oficial `@openai/codex` (`codex exec -s read-only`). Úsalo cuando el usuario
  pida contrastar un informe, revisar código/diffs o validar cálculos con ChatGPT.
---

# Segunda opinión con ChatGPT (`codex-cli`)

Usa el CLI oficial `codex` en **modo estricto de solo lectura** para consultar a ChatGPT/Codex sin editar archivos ni tocar credenciales.

## Comando estándar

```powershell
codex exec -s read-only --skip-git-repo-check --ephemeral --color never -C "<DIRECTORIO_TRABAJO>" -o "<ARCHIVO_SALIDA>" "<PROMPT_CLARO_Y_ACOTADO>"
```

## Reglas operativas
1. **Solo lectura siempre:** incluye `-s read-only` y nunca pases `--dangerously-bypass-approvals-and-sandbox` ni `--approve-for-me`.
2. **Sin secretos en el prompt:** no envíes claves, tokens ni archivos `.env`; pasa solo rutas concretas o preguntas acotadas.
3. **Salida limpia:** usa `-o <archivo>` (por ejemplo en `scratch/codex_reply.md`) y lee ese archivo para resumir los hallazgos al usuario.
4. **Criterios binarios al auditar:** en revisiones de informes, código o diffs, pide al juez responder cada criterio con `PASS` o `FAIL` y una línea de evidencia (sin escalas `1–5`; ante la duda, `FAIL`) y cerrar con un veredicto (`APTO`, `CORREGIR` o `REHACER`).
5. **Si falla por sesión no iniciada (`401` / `login`):** detente y pide al usuario que ejecute `codex login` una vez en su terminal (*Sign in with ChatGPT*) y luego reintenta.
6. **Red en Windows:** si `codex exec` falla dentro del sandbox de Antigravity por falta de red, solicita confirmación explícita (o aprobación del comando fuera del sandbox) indicando el destino (`api.openai.com` / CLI `codex` en modo solo lectura) antes de reintentar con `BypassSandbox: true`.
