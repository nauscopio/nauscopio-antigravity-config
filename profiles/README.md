# Perfiles públicos de Nauscopio

**Núcleo V11.2.4 · TRA V1.0.2 · OPS V1.8 · 23 de diciembre de 2026.** La revisión afecta a Antigravity, Gemini web, ChatGPT y Chat On Steroids. Los perfiles de Codex conservan su propio núcleo y sus pruebas.

Esta revisión parte de la edición saneada del 11-12-2026. El [núcleo común](../examples/nauscopio/README.md) contiene las reglas y skills reutilizables; no mantener fuentes normativas independientes. Codex conserva R1.3 (OPS V1.6) como referencia histórica y publica R1.4 (OPS V1.7) como copia separada experimental, sin sustituir el núcleo vigente.

| Entorno | Entrada |
| --- | --- |
| Antigravity / Gemini | [Configuración global y proyecto](../README.md) |
| Orca con Codex | [Lanzador y permisos](#lanzador-de-orca-y-permisos) · [Data360](#data360-bajo-demanda) · [Consulta editorial](#orca-con-codex) · [Fragmento de AGENTS.md](orca/AGENTS.md) |
| Revisores de Orca | [Astra y Neon para texto](orca/astra-neon.md) · [Pruebas sin conexión](VALIDACION.md#astra-y-neon-en-windows) |
| T3 Code | [Cuatro acciones para el proyecto](t3/README.md) |
| ChatGPT personal y proyecto | [ChatGPT R2 / R9](chatgpt/README.md) |
| Chat On Steroids | [CoS R9 y adaptador V1.6-R7](chat-on-steroids/README.md) |
| Codex (experimental) | [R1.4, hooks, integridad y pruebas](codex-r1.4/README.md) · NO APTO para activación ni delegación |
| Codex histórico | [R1.3, hooks y pruebas](codex/README.md) · instantánea OPS V1.6 congelada |

Las copias públicas conservan las instrucciones reutilizables; se generalizan las rutas, ejemplos y observaciones ligadas a una cuenta. No se distribuyen credenciales, memorias, configuraciones MCP operativas, historiales privados, informes en curso ni registros internos de validación. Los nombres de modelos no acreditan acceso. No se cambian permisos ni se instala nada automáticamente.

## Orca con Codex

Integra el [fragmento editorial](orca/AGENTS.md) en el `AGENTS.md` de la raíz del espacio de trabajo. Conserva las demás instrucciones del proyecto. El fragmento presupone que la carpeta `.agents` está dentro de `taller/`. Ajusta las dos rutas antes de usarlo.

| Raíz abierta en Orca | Prefijo de las dos rutas |
| --- | --- |
| Espacio de mantenimiento con la carpeta de trabajo `taller/` | `taller/.agents/` |
| Raíz del repositorio público | `examples/nauscopio/.agents/` |
| Carpeta `examples/nauscopio/` | `.agents/` |

Comprueba que se pueden leer la [guía](../examples/nauscopio/.agents/skills/nauscopio-editorial/SKILL.md) y el [registro público](../examples/nauscopio/.agents/skills/nauscopio-editorial/correcciones-estilo.md). La regla se aplica a la edición de textos de Nauscopio en ese espacio. No requiere instalar el perfil experimental de Codex ni cambiar permisos.

Abre un chat nuevo y pide una corrección breve sin nombrar los archivos. Antes de dar por buena la activación, verifica en las herramientas que se leyeron ambos textos antes de responder. Para revertir el cambio, retira solo el fragmento añadido.

## Lanzador de Orca y permisos

En **Ajustes → Agentes → Permisos**, toma **Pedir aprobación** como referencia para chats nuevos. Conserva los chats existentes. Al cambiar de proveedor, revisa el modo del chat antes de continuar. Los [argumentos personalizados](https://github.com/stablyai/orca/blob/2d3bcd8f7ad20ac9fbd50d17157d68a813ee0189/docs/site/content/docs/settings.mdx) pueden mantenerse aunque cambie la preferencia general.

Si el chat no indica **Pedir aprobación**, no continúes con la prueba. En el siguiente turno autorizado, comprueba los argumentos efectivos del proceso correspondiente sin guardar la línea completa. En Claude debe faltar `--dangerously-skip-permissions` y en Codex, `--dangerously-bypass-approvals-and-sandbox`. Si el modo y el proceso discrepan, detén la tarea afectada. Pedir aprobación no garantiza aislamiento. Para acreditar solo lectura hay que comprobar por separado una lectura permitida y una escritura denegada sobre un testigo autorizado, con inventario y huellas intactos.

### Codex solo dentro de Orca

Si deseas prescindir de los servidores de Node y de control del ordenador en Orca, guarda primero el comando y los argumentos anteriores. En **Ajustes → Agentes**, abre la [fila de Codex](https://github.com/stablyai/orca/blob/2d3bcd8f7ad20ac9fbd50d17157d68a813ee0189/docs/site/content/docs/model/agents-sessions.mdx). Conserva el ejecutable en **Comando** y añade cada par `-c` una sola vez en **Argumentos**, junto a las opciones compatibles. Este ejemplo muestra la orden resultante sin otras personalizaciones.

```text
codex -c mcp_servers.node_repl.enabled=false -c plugins.unified-computer-use@openai-bundled.mcp_servers.cua_repl.enabled=false
```

Usa el ejemplo solo si existen esas definiciones y `node_repl` dispone de un transporte válido. La segunda clave corresponde a un [servidor de complemento](https://developers.openai.com/plugins/build/plugins). Comprueba en un chat nuevo que ambos están desactivados. Si faltan las definiciones o falla el arranque, restaura los argumentos anteriores. Evita trasladar estos ajustes al TOML compartido. Desktop, abierto por separado, conserva su propia configuración. Comprueba allí las capacidades que ya tenía. Para deshacer el cambio, retira solo los dos pares añadidos.

**Analítica y conexiones.** [`analytics.enabled=false`](https://developers.openai.com/codex/config-reference/) desactiva el exportador integrado de métricas de Statsig. Los exportadores OTLP configurados expresamente funcionan por separado. Si Desktop inicia el proceso con `features.statsig_gates=true`, ese [argumento tiene prioridad](https://developers.openai.com/codex/config-basic/) sobre `statsig_gates=false` en la sección `[features]` de `config.toml`. El valor efectivo depende del arranque. Ninguno de estos ajustes garantiza ausencia de conexiones. Comprueba el tráfico del proceso por separado si necesitas verificarlo. Evita copiar claves experimentales de otra versión.

## Data360 bajo demanda

El protocolo MCP permite que cada cliente use herramientas externas. Deja desactivado el servidor opcional [Data360 del Banco Mundial](https://worldbank.github.io/data360-mcp/) en **Orca y Antigravity por separado**. Si falta y no lo necesitas, déjalo sin añadir. Comprueba también si aparece por otra vía, como el proveedor o un complemento. Conserva el INE y los demás servidores.

- **Orca.** En [Servidores MCP](https://github.com/stablyai/orca/blob/2d3bcd8f7ad20ac9fbd50d17157d68a813ee0189/docs/site/content/docs/agents/mcp-servers.mdx), comprueba el equipo, los agentes y los espacios de trabajo, incluidos los futuros. Un servidor nuevo puede quedar disponible para varios agentes. Deja Data360 sin asignar por defecto. Limita cualquier asignación temporal al agente y al espacio autorizados y retírala al terminar. Comprueba el resultado en una sesión nueva. Los agentes que ya se ejecutan en terminales abiertas conservan los servidores con los que arrancaron.
- **Chat de Codex en Orca.** Usa [`/mcp`](https://github.com/stablyai/orca/blob/2d3bcd8f7ad20ac9fbd50d17157d68a813ee0189/docs/site/content/docs/agents/native-chat.mdx) para [consultar el estado](https://github.com/stablyai/orca/blob/2d3bcd8f7ad20ac9fbd50d17157d68a813ee0189/src/main/codex/structured/session-lifecycle/codex-session-mcp.ts#L106-L134). La consulta no garantiza ausencia de tráfico de red. El interruptor puede [guardar `enabled`](https://github.com/stablyai/orca/blob/2d3bcd8f7ad20ac9fbd50d17157d68a813ee0189/src/main/codex/structured/session-lifecycle/codex-mcp-enabled-write.ts#L7-L43) en la configuración de usuario y también en el TOML de origen si Orca refleja un servidor de ese perfil. **Si Desktop comparte el perfil o desconoces el origen, limítate a consultar el estado.** Solo si has identificado el origen y tienes autorización específica para modificarlo, habilita Data360 desde `/mcp` y deshabilítalo al terminar. Si no aparece el interruptor, limítate a consultar el estado y revisa el origen. Mantén los dos ajustes exclusivos de Orca en el comando de lanzamiento anterior.
- **Antigravity CLI.** En [`/mcp`](https://antigravity.google/docs/mcp/?tab=cli), selecciona `worldbank-data360`, pulsa Intro y elige **Enable** para la consulta. Al terminar, vuelve a `/mcp`, elige **Disable** y confirma el estado desactivado. **Restart** puede reactivar el servidor.

En Antigravity, haz una copia de `mcp_config.json` e integra solo la entrada necesaria en `mcpServers`, sin duplicarla. `disabled` debe ser el booleano `true`. La cadena `"true"` y el número `1` son incorrectos. No importes este JSON en Orca suponiendo que respetará el mismo ajuste. Consulta la [plantilla de ejemplo](../global/mcp_config.example.json).

En ambos clientes, confirma el estado final antes de otra consulta. Una entrada en caché no demuestra que se haya usado el servidor ni descarta una conexión. Para revertir una prueba, restaura solo la asignación o entrada modificada a partir del respaldo y comprueba que el resto sigue igual.

### Comprobación sin conexión

Desde la raíz de la distribución, verifica la entrada de Data360 con Python. El código de salida debe ser 0. Si en una copia omites `disabled` o lo sustituyes por `false`, `1` o `"true"`, debe ser 1. Esta prueba solo comprueba el valor leído en la plantilla.

```bash
python -I -B -c "import json, pathlib, sys; data = json.loads(pathlib.Path('global/mcp_config.example.json').read_text(encoding='utf-8')); sys.exit(data['mcpServers']['worldbank-data360'].get('disabled') is not True)"
```

## Lecturas y contexto en Codex

Para investigar una incidencia, localiza primero su código y lee el fragmento con sus dependencias. Si el proyecto exige revisar todo el documento, comprueba el principio, la continuidad de los tramos y el final. Recupera las partes que falten antes de emitir un dictamen. Puedes agrupar consultas independientes si distingues los resultados y los errores de cada una.

En Antigravity, consulta las [preferencias generales](../global/GEMINI.md) y las [reglas de Base Workflow](../global/plugins/base-workflow/rules/AGENTS.md). En Codex, estos dos ajustes pueden probarse por separado. El primero limita la salida de una herramienta y el segundo pide respuestas breves sin perder las pruebas ni los riesgos.

```toml
tool_output_token_limit = 4000
developer_instructions = "Sé breve por defecto. Conserva lo pedido, pruebas y riesgos. Agrupa consultas independientes, filtra salidas y reutiliza lecturas vigentes salvo obligación. Lee íntegro lo obligatorio y recupera por tramos lo truncado."
```

**Prueba opcional.** Usa una copia de prueba de `config.toml` y guarda la versión anterior. Coloca las dos claves en la raíz, antes de la primera sección entre corchetes. Si ya existen, compara sus valores y evita duplicarlas. Conserva las instrucciones propias del proyecto. Estos ajustes son independientes de los perfiles experimentales de Codex R1.3 y R1.4.

Abre una conversación nueva y comprueba los valores efectivos. En Orca verifica también las instrucciones del agente y sus permisos. Un ajuste del cliente puede cambiar lo que recibe el modelo. Si no puedes comprobar la carga, déjala pendiente. Para volver al estado previo, restaura solo las claves modificadas y retira las que hayas añadido. Verifica el resultado en otra conversación.

**Qué medir.** Cuenta la entrada, la salida y todas las consultas adicionales. Una lectura recortada puede obligar a pedir el mismo contenido de nuevo. Consulta la [prueba y sus límites](VALIDACION.md#consumo-de-contexto-en-codex).

[Comprobaciones reproducibles y alcance](VALIDACION.md).
