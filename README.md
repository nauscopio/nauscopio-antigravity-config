# nauscopio-antigravity-config

Configuración ligera y probada de **Antigravity** utilizada en el proyecto **Nauscopio**.

**Principio:** menos andamio, cero MCPs innecesarios y más verificación determinista en shell (`validate_local.py`, `unittest`) frente a prompts inflados.

## Estructura

```text
nauscopio-antigravity-config/
├── global/
│   ├── GEMINI.md                          # Reglas globales del usuario
│   ├── plugins/
│   │   └── base-workflow/                 # Flujo base (spec-delivery, adversarial-review, deep-research, verify-readonly)
│   └── skills/
│       └── chatgpt-second-opinion/        # Segunda opinión de solo lectura vía @openai/codex
├── examples/
│   └── nauscopio/
│       ├── AGENTS.md                                  # Reglas de proyecto ligeras (28 líneas)
│       ├── NAUSCOPIO-Directivas-IA-V11.2.3-R3.md      # Paquete portable único para Gemini web, Claude o ChatGPT
│       ├── NAUSCOPIO-ChatGPT-Instrucciones-V11.2.3-R3.txt # Versión compacta para Custom Instructions o Gems
│       └── tools/
│           └── validate_local.py                      # Puerta determinista en Python stdlib (11 checks)
├── .gitignore
└── README.md
```

## Instalación

Puedes clonar el repositorio o descargarlo en ZIP desde GitHub (**Code → Download ZIP**).

| Origen en este repo | Destino en Windows | Destino en macOS / Linux |
| :--- | :--- | :--- |
| `global/GEMINI.md` | `%USERPROFILE%\.gemini\config\GEMINI.md` | `~/.gemini/config/GEMINI.md` |
| `global/plugins/base-workflow/` | `%USERPROFILE%\.gemini\config\plugins\base-workflow\` | `~/.gemini/config/plugins/base-workflow/` |
| `global/skills/chatgpt-second-opinion/` | `%USERPROFILE%\.gemini\config\skills\chatgpt-second-opinion\` | `~/.gemini/config/skills/chatgpt-second-opinion/` |
| `examples/nauscopio/` | Referencia para la raíz de tu propio proyecto (`AGENTS.md` + `tools/`) | Referencia para la raíz de tu propio proyecto |

## Seguridad

- Este repositorio **no** contiene credenciales, claves API ni rutas personales.
- **Nunca** borres ni sobrescribas a ciegas `%USERPROFILE%\.gemini\` completo: esa carpeta guarda también tus conversaciones, caché y estado de Antigravity. Copia solo los archivos o subcarpetas concretas.
