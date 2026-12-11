# nauscopio-antigravity-config

Configuración ligera y probada de **Antigravity** utilizada en el proyecto **Nauscopio**.

<a href="antigravity://open?prompt=Revisa%20el%20repositorio%20https%3A%2F%2Fgithub.com%2Fnauscopio%2Fnauscopio-antigravity-config%20y%20gu%C3%ADame%20paso%20a%20paso%20para%20instalar%20solo%20los%20archivos%20que%20me%20interesen%20seg%C3%BAn%20mi%20sistema%20operativo%2C%20sin%20sobrescribir%20~%2F.gemini%2F%20completo%20y%20pidiendo%20confirmaci%C3%B3n%20antes%20de%20escribir.">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://antigravity.google/assets/image/buttons/open_dark_32.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://antigravity.google/assets/image/buttons/open_light_32.svg" />
    <img height="32" alt="Open in Antigravity" src="https://antigravity.google/assets/image/buttons/open_dark_32.svg" />
  </picture>
</a>

**Principio:** menos andamio, MCPs selectivos solo ante necesidad real (datos públicos en local) y más verificación determinista en shell y hooks (`validate_local.py`, `stop-check.mjs`, `unittest`) frente a prompts inflados.

## Estructura

```text
nauscopio-antigravity-config/
├── global/
│   ├── GEMINI.md                          # Reglas globales del usuario
│   ├── mcp_config.example.json            # Ejemplo saneado de MCPs selectivos (INE local + World Bank Data360)
│   ├── plugins/
│   │   └── base-workflow/                 # Flujo base (spec-delivery, adversarial-review, deep-research, verify-readonly + hooks)
│   └── skills/
│       ├── chatgpt-second-opinion/        # Segunda opinión de solo lectura vía @openai/codex
│       ├── gemini-frontend-design/        # Skill oficial de diseño UI/web de Google Gemini (Apache-2.0)
│       └── swarm-protocol/                # Protocolo adaptativo (fases 0–5) solo para sesiones /swarm
├── examples/
│   └── nauscopio/
│       ├── .agents/
│       │   ├── hooks.json                 # Hook Stop del proyecto (nauscopio-stop-check)
│       │   ├── hooks/stop-check.mjs       # Ejecuta unittest y node --check al detectar cambios en tools/ o assets/
│       │   └── skills/
│       │       ├── nauscopio-editorial/   # Revisión, edición y humanización editorial + correcciones-estilo.md
│       │       └── nauscopio-frontend-design/ # Diseño visual y accesibilidad WCAG 2.2 (V1.2.0) + pruebas-visuales.md
│       ├── AGENTS.md                                  # Reglas de proyecto ligeras (28 líneas)
│       ├── DESIGN.md                                  # Identidad visual V1.1.0 (tokens YAML/MD, contraste y componentes)
│       ├── NAUSCOPIO-Directivas-IA-V11.2.3-R3.md      # Paquete portable único para Gemini web, Claude o ChatGPT
│       ├── NAUSCOPIO-ChatGPT-Instrucciones-V11.2.3-R3.txt # Guía compacta de referencia para Proyectos de ChatGPT
│       ├── NAUSCOPIO-Gemini-Global-R1.txt             # Preferencias personales generales para Gemini web (Ajustes → Instrucciones)
│       ├── NAUSCOPIO-Gemini-Instrucciones-V11.2.3-R2.txt # Instrucciones para Habilidad de Nauscopio en Gemini web (junto al -R3.md)
│       └── tools/
│           ├── validate_local.py                      # Puerta determinista en Python stdlib (HTML/CSS/SVG/ARIA/GOV-10, --check-js, --pair, --base)
│           ├── test_validate_local.py                 # Batería unitaria autónoma del validador (sin red)
│           ├── check_design_tokens.py                 # Verificador determinista de DESIGN.md frente al CSS vigente
│           └── test_check_design_tokens.py            # Batería unitaria del verificador de tokens (21 tests)
├── .gitignore
└── README.md
```

## Instalación

Puedes clonar el repositorio o descargarlo en ZIP desde GitHub (**Code → Download ZIP**).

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

Códigos de salida de `validate_local.py`: `0` = limpio, `1` = hallazgos en `stderr` con código de regla, `2` = archivo o dependencia no disponible (`SIN ACCESO`).

## Seguridad

- Este repositorio **no** contiene credenciales, claves API ni rutas personales.
- **Nunca** borres ni sobrescribas a ciegas `%USERPROFILE%\.gemini\` completo: esa carpeta guarda también tus conversaciones, caché y estado de Antigravity. Copia solo los archivos o subcarpetas concretas.
