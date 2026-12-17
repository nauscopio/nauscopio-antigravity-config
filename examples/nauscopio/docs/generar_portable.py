from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
NAMES = [
    "nauscopio-debug-mirrors.md",
    "nauscopio-audit-code.md",
    "nauscopio-audit-content.md",
    "nauscopio-translation.md",
    "nauscopio-agent-orchestration.md",
]
VERSION = "V11.2.3"
HEADER = (
    "# NAUSCOPIO — Directivas IA "
    + VERSION
    + " · OPS V1.7 · 16-12-2026"
    + "\n\nFuente maestra: cinco módulos (GOV/COD/CNT V11.2.3, TRA V1.0.1 y OPS V1.7) en `.agents/rules/`. Cuerpo íntegro, sin cabeceras de activación de plataforma. Consultar también `docs/regresiones.md` y `README.md` cuando corresponda.\n\n"
)

parts = []
for name in NAMES:
    source = (ROOT / ".agents/rules" / name).read_text(encoding="utf-8")
    source = source.replace("\r\n", "\n")
    parts.append(re.sub(r"\A---\n.*?\n---\n", "", source, count=1, flags=re.S).strip())

output = HEADER + "\n\n---\n\n".join(parts) + "\n"
(ROOT / f"NAUSCOPIO-Directivas-IA-{VERSION}-R3.md").write_text(
    output, encoding="utf-8", newline="\n"
)
