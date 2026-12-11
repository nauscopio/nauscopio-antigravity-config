# nauscopio-antigravity-config

Configuraciones públicas de **Antigravity/Gemini, ChatGPT y Chat On Steroids** utilizadas en el proyecto **Nauscopio**. Edición saneada del 11-12-2026. Para agentes de IA, consulta [`llms.txt`](llms.txt).

**Principio:** menos andamio, MCPs selectivos solo ante necesidad real (datos públicos en local) y más verificación determinista en shell y hooks (`validate_local.py`, `stop-check.mjs`, `unittest`) frente a prompts inflados.

## Estructura

```text
nauscopio-antigravity-config/
├── global/                         # Antigravity: GEMINI.md, MCP de ejemplo, plugins, skills
├── examples/nauscopio/              # Núcleo común + perfil Antigravity R3
│   ├── .agents/rules/               # GOV, COD, CNT, TRA, OPS
│   ├── .agents/hooks/               # Hook Stop de Antigravity
│   ├── .agents/skills/              # Editorial V1.1.0, frontend V1.2.0, traducción, auditoría, release
│   ├── AGENTS.md
│   ├── DESIGN.md                    # V1.1.0
│   ├── README.md                   # Inventario y activos externos fijados por SHA
│   ├── Directivas y perfiles Gemini web
│   ├── docs/                       # Regresiones, generador del portable y plantilla
│   └── tools/                      # Validadores, auditor, tests y MCP de ejemplo
├── profiles/
│   ├── chatgpt/                    # Personal R2, proyecto R9, portable R5
│   └── chat-on-steroids/            # AGENTS R9, adaptador V1.6-R6 + 4 referencias, tools
├── llms.txt                        # Índice compacto para agentes
└── README.md
```

## Elegir una configuración

- **Antigravity/Gemini:** [global](global/GEMINI.md) y [proyecto de ejemplo](examples/nauscopio/README.md).
- **ChatGPT:** [perfil personal R2, proyecto R9 y portable R5](profiles/chatgpt/README.md). El R3 anterior se conserva como referencia histórica.
- **Chat On Steroids:** [AGENTS R9 y adaptador V1.6-R6](profiles/chat-on-steroids/README.md).
- **Recursos comunes:** [directivas y skills](examples/nauscopio/README.md), incluido el [humanizador editorial V1.1.0](examples/nauscopio/.agents/skills/nauscopio-editorial/SKILL.md) y sus [patrones](examples/nauscopio/.agents/skills/nauscopio-editorial/correcciones-estilo.md). El portable R3 de Antigravity y R5 de ChatGPT conservan el mismo cuerpo normativo; no cargar ambos.
- [Mapa de perfiles](profiles/README.md) y [documentación oficial de Antigravity para agentes](https://antigravity.google/llms.txt).

## Instalación

Puedes clonar el repositorio o descargarlo en ZIP desde GitHub (**Code → Download ZIP**). Compara y respalda archivos antes de copiar. Para ChatGPT y CoS usa los README de los perfiles correspondientes; la tabla siguiente corresponde exclusivamente a Antigravity.

| Origen en este repo | Destino en Windows | Destino en macOS / Linux |
| :--- | :--- | :--- |
| `global/GEMINI.md` | `%USERPROFILE%\.gemini\config\GEMINI.md` | `~/.gemini/config/GEMINI.md` |
| `global/mcp_config.example.json` | Copiar y adaptar ruta local a `%USERPROFILE%\.gemini\config\mcp_config.json` (opcional) | `~/.gemini/config/mcp_config.json` (opcional) |
| `global/plugins/base-workflow/` | `%USERPROFILE%\.gemini\config\plugins\base-workflow\` | `~/.gemini/config/plugins/base-workflow/` |
| `global/skills/chatgpt-second-opinion/` | `%USERPROFILE%\.gemini\config\skills\chatgpt-second-opinion\` | `~/.gemini/config/skills/chatgpt-second-opinion/` |
| `global/skills/gemini-frontend-design/` | `%USERPROFILE%\.gemini\config\skills\gemini-frontend-design\` | `~/.gemini/config/skills/gemini-frontend-design/` |
| `global/skills/swarm-protocol/` | `%USERPROFILE%\.gemini\config\skills\swarm-protocol\` | `~/.gemini/config/skills/swarm-protocol/` |
| `examples/nauscopio/` | Referencia para la raíz de tu propio proyecto (`AGENTS.md`, `DESIGN.md`, `.agents/` y `tools/`) | Referencia para la raíz de tu propio proyecto |

## Verificación rápida tras descargar

Requisitos: Python 3.10+ para validación ordinaria de HTML/XML/SVG, y **Node.js** para `--check-js`, los hooks y la batería completa de pruebas unitarias (`test_validate_local.py`).

```bash
# Desde la raíz del repositorio: validar el SVG incluido (salida 0)
python -B examples/nauscopio/tools/validate_local.py global/plugins/base-workflow/assets/logo.svg

# Desde examples/nauscopio/: ejecutar la batería unitaria autónoma del validador
cd examples/nauscopio
python -B -m unittest tools/test_validate_local.py -v
```

Para CoS, desde la raíz del repositorio:

```bash
cd profiles/chat-on-steroids
python -B -m unittest -b -v tools/test_validate_local.py
```

El adaptador público utiliza el motor compartido; en una instalación separada consulta `NAUSCOPIO_MASTER`. El comprobador de diseño exige las cuatro fuentes CSS/JS verificadas, **no incluidas** en este repositorio: [descargas fijadas por commit](examples/nauscopio/README.md#diseño-obtener-las-cuatro-fuentes-si-se-necesitan). No se acredita la carga automática de las skills ni el funcionamiento de una instalación por haber descargado los archivos.

Códigos de salida de `validate_local.py`: `0` = limpio, `1` = hallazgos en `stderr` con código de regla, `2` = archivo o dependencia no disponible (`SIN ACCESO`).

## Seguridad

- La edición pública excluye credenciales, claves API, rutas personales, estado de cuentas, memoria privada, borradores y registros operativos. Usar únicamente plantillas saneadas; no subir configuraciones reales ni historiales.
- **Nunca** borres ni sobrescribas a ciegas `%USERPROFILE%\.gemini\` completo: esa carpeta guarda también tus conversaciones, caché y estado de Antigravity. Copia solo los archivos o subcarpetas concretas.
