# Perfiles públicos de Nauscopio

**Núcleo V11.2.4 · TRA V1.0.2 · OPS V1.8 · 23 de diciembre de 2026.** La revisión afecta a Antigravity, Gemini web, ChatGPT y Chat On Steroids. Los perfiles de Codex conservan su propio núcleo y sus pruebas.

Esta revisión parte de la edición saneada del 11-12-2026. El [núcleo común](../examples/nauscopio/README.md) contiene las reglas y skills reutilizables; no mantener fuentes normativas independientes. Codex conserva R1.3 (OPS V1.6) como referencia histórica y publica R1.4 (OPS V1.7) como copia separada experimental, sin sustituir el núcleo vigente.

| Entorno | Entrada |
| --- | --- |
| Antigravity / Gemini | [Configuración global y proyecto](../README.md) |
| Orca con Codex | [Consulta editorial](#orca-con-codex) · [Fragmento de AGENTS.md](orca/AGENTS.md) |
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
