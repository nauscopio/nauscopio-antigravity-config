"""Generar R3 con la misma cabecera y el mismo orden que el verificador."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_config_sync import HEADER, R3, RULES, module_body, read_text


def main():
    parts = [module_body(read_text(ROOT / name)) for name in RULES]
    output = HEADER + "\n\n---\n\n".join(parts) + "\n"
    (ROOT / R3).write_text(output, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
