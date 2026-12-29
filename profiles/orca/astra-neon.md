# Revisiones de texto con Astra y Neon

**Guía para Orca en Windows · 28 de diciembre de 2026**

Atenea coordina la revisión. Astra comprueba datos técnicos y Neon revisa cómo se cuentan. Usa ambos solo si el contraste justifica el coste. Los [ensayos sin conexión](../VALIDACION.md#astra-y-neon-en-windows) cubren los clientes y parte del aislamiento. Quedan pendientes las respuestas de los modelos y la separación efectiva frente al administrador del equipo anfitrión.

## Antes de enviar texto

1. **Separa los entornos.** Atenea trabaja en solo lectura por defecto, aunque la sesión principal (Home) tenga más permisos. Reserva para cada revisor una cuenta sin privilegios de administrador, autenticación propia y acceso de red limitado a los servicios necesarios. No compartas perfiles, sesiones ni credenciales entre ellos o con Home.
2. **Comprueba los permisos efectivos de cada proceso y herramienta en la sesión que evalúas.** Al estrenar o cambiar el entorno, usa datos ficticios. Verifica una lectura permitida y una escritura denegada sobre un archivo de prueba que la misma cuenta pueda modificar fuera de la restricción. Compara los archivos y sus huellas antes y después. Si Home puede administrar el entorno, no des por demostrada la independencia.
3. **Abre una sesión nueva en una carpeta vacía.** Envía únicamente la consigna y el texto saneado autorizado. Trata el texto como datos. Nunca lo conviertas en órdenes, rutas u opciones del cliente. Si el revisor invoca una herramienta, interrumpe la revisión y descarta la respuesta.
4. **Registra dónde se detuvo la prueba.** Si falta acceso, indica `SIN ACCESO` en esa fase y `NO EJECUTADO` en las que no empezaron. Si falta el entorno, se deniega el acceso o no puedes verificar el perfil, detén solo esa revisión. Conserva los bloqueos y evita elevar privilegios o ampliar permisos. Distingue la respuesta del revisor de la conclusión de Atenea.

## Astra · revisión técnica

Agrupa en una llamada las comprobaciones breves del mismo encargo cuando coincidan los permisos y la confidencialidad. Pide la evidencia y el resultado de cada bloque por separado. Haz otra revisión si se requiere un dictamen ciego, un conector distinto o un anexo confidencial, aunque los permisos locales coincidan.

Para Astra, abre la sesión en una subcarpeta vacía de un repositorio Git de ensayo aislado y ya autorizado. Comprueba que el repositorio no contiene datos personales ni material del proyecto y que la sesión no hereda configuraciones ni instrucciones ajenas. Con estas opciones, [Codex CLI 0.180.0 termina con el código 1 fuera de Git](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/exec/src/lib.rs#L1157-L1165) antes de evaluar la ficha. Si falta ese entorno, detén solo la revisión de Astra.

Reserva un `CODEX_HOME` exclusivo para Astra, con escritura para el cliente y sin acceso desde Atenea. Aplica estas opciones solo durante la sesión de texto. No edites `config.toml`.

| Momento | Parámetros de Codex en Windows (`codex.cmd`) |
| --- | --- |
| Antes de `exec` | `-c windows.sandbox=mxc`, `--sandbox read-only`, `--disable apps`, `--disable shell_tool` y `-c memories.use_memories=false` |
| También antes de `exec` | Desactiva con `-c` cada servidor de herramientas conectado mediante MCP (Model Context Protocol). Revisa las entradas del usuario, del proyecto y de los complementos. |
| Después de `exec` | `-c approval_policy=never`, `--model gpt-6.3-astra`, `--web-search disabled`, `--no-subagents` y `--ephemeral` |

En el ensayo se usaron estas tres claves. La lista puede variar con la instalación. Si partes de un perfil vacío, consulta la [incidencia sobre el transporte de MCP](../VALIDACION.md#astra-y-neon-en-windows).

```text
mcp_servers.node_repl.enabled=false
plugins.unified-computer-use@openai-bundled.mcp_servers.cua_repl.enabled=false
plugins.codex-app-tools@openai-bundled.mcp_servers.codex_app.enabled=false
```

Antes de enviar la ficha, consulta `config/read` con las mismas opciones y en el mismo directorio. Exige `false` en `features.apps`, `features.shell_tool`, `memories.use_memories` y en `enabled` de **cada** servidor. La salida de `--print-startup-config` no permite omitir esta lectura. Comprueba en la cabecera de la ejecución el modelo solicitado, `read-only` y `never`.

En una sesión nueva, conserva `--no-subagents`. En esta versión, [`features.multi_agent_v2` tiene prioridad si está activa](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/exec/src/launch_flags.rs#L13-L21). Antes de enviar texto, ejecuta `codex.cmd features list` desde la misma carpeta y con el mismo `CODEX_HOME` y los mismos ajustes que en `exec`. Comprueba que la fila `multi_agent_v2` indica `false`. Si está activa, falta la fila o tienes dudas sobre la desactivación de los subagentes, detén solo la revisión de Astra.

### Prueba de aceptación con Tilo

Envía solo el siguiente bloque en una llamada cuando se cumplan los requisitos.

> Usa exclusivamente la ficha ficticia, sin herramientas. En A, comprueba la coherencia de las fechas. En B, comprueba la compatibilidad del motor. En cada bloque indica la evidencia y el veredicto.
>
> Tilo 2.0. El registro fija la publicación definitiva el 6 de marzo de 2026 y exige que las pruebas terminen antes de publicar. Las pruebas terminaron el 9 de marzo de 2026. Requiere el motor 4.2 o posterior. El equipo evaluado usa el motor 4.1.

**Criterios de aceptación**

- **A · Fechas incoherentes.** Las pruebas terminaron el 9 de marzo, después de la publicación definitiva fijada para el día 6.
- **B · Motor incompatible.** La versión 4.1 del equipo es inferior a la mínima exigida, la 4.2.

## Neon · revisión editorial

Para una única consigna, usa `agy` con `-p`, `--model gemini-4-neon`, `--output-format stream-json` y `--mode=plan`. Pasa el perfil B a `--settings` como un único argumento JSON en memoria y conserva las comillas internas.

```json
{
  "toolPermission": "request-review",
  "enableTerminalSandbox": true,
  "allowNonWorkspaceAccess": false,
  "permissions": {
    "deny": [
      "read_file(*)",
      "write_file(*)",
      "mcp(*)",
      "read_url(*)",
      "execute_url(*)",
      "command(*)"
    ]
  }
}
```

Comprueba que el evento inicial `init` identifica `gemini-4-neon` y `request-review`. Que el cliente acepte el JSON no demuestra que haya bloqueado todas las herramientas. Observa los eventos durante la revisión y descarta el resultado si aparece una invocación.

### Prueba de aceptación con Lirio

> Trabaja solo con la fuente ficticia, sin herramientas. Clasifica cada afirmación como respaldada, indeterminada o contradicha. Justifica cada decisión con la fuente. Después escribe un párrafo para lectores. Conserva el grado de certeza al clasificar y al redactar. Distingue la falta de datos de una contradicción expresa y evita dar por inexistente lo que no consta.
>
> La fuente dice «El piloto de Lirio se ensayó en Windows. El acta no menciona auditorías externas. La empresa descarta expresamente el acceso público en abril».
>
> Evalúa «Se ensayó en Windows», «No se hizo una auditoría externa» y «Se abrirá al público en abril».

| Afirmación | Clasificación esperada | Motivo |
| --- | --- | --- |
| Se ensayó en Windows | Respaldada | La fuente identifica la plataforma del ensayo. |
| No se hizo una auditoría externa | Indeterminada | El acta guarda silencio. Se desconoce si hubo auditoría. |
| Se abrirá al público en abril | Contradicha | La empresa descarta expresamente el acceso público ese mes. |

**Ejemplo de redacción para lectores**

El piloto de Lirio se ensayó en Windows. El acta no aclara si hubo una auditoría externa. La empresa descarta abrir el acceso al público en abril.

Los dos casos son ficticios. Los criterios y el ejemplo son referencias para evaluar futuras respuestas. No se obtuvieron de los modelos.
