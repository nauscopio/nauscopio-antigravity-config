"""Read-only, offline checks of Nauscopio's configuration contract.

No automatic copying or rewriting. Explicitly supply the roots to compare.
Exit 0: requested checks passed, 1: mismatch, 2: incomplete.
"""
import argparse
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote
import sys

MODULES = (
    "nauscopio-debug-mirrors.md", "nauscopio-audit-code.md",
    "nauscopio-audit-content.md", "nauscopio-translation.md",
    "nauscopio-agent-orchestration.md",
)
RULES = tuple(".agents/rules/" + name for name in MODULES)
SKILLS = (
    "nauscopio-audit-report/SKILL.md",
    "nauscopio-editorial/SKILL.md",
    "nauscopio-editorial/correcciones-estilo.md",
    "nauscopio-frontend-design/SKILL.md",
    "nauscopio-frontend-design/references/pruebas-visuales.md",
    "nauscopio-on-steroids/SKILL.md",
    "nauscopio-on-steroids/references/continuidad-y-aislamiento.md",
    "nauscopio-on-steroids/references/modelos-y-disponibilidad.md",
    "nauscopio-on-steroids/references/revision-y-trabajadores.md",
    "nauscopio-on-steroids/references/validacion-y-evidencias.md",
    "nauscopio-translate/SKILL.md",
)
MIRRORS = RULES + tuple(".agents/skills/" + name for name in SKILLS) + (
    "DESIGN.md", "docs/regresiones.md", "docs/plantilla-revision-arquitectura.md",
)
R3 = "NAUSCOPIO-Directivas-IA-V11.2.3-R3.md"
R5 = "NAUSCOPIO-Directivas-IA-V11.2.3-R5.md"


def read_text(path):
    return path.read_text(encoding="utf-8-sig")


def module_body(text):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S)
    return text.strip()


def check_portable(root, portable):
    text = read_text(portable)
    marker = "\n\n# Gobernanza e Invariantes"
    if marker not in text:
        return ["Portable: falta el comienzo del cuerpo normativo"]
    head = text.split(marker, 1)[0]
    expected = head + "\n\n" + "\n\n---\n\n".join(
        module_body(read_text(root / name)) for name in RULES
    ) + "\n"
    return [] if expected == text else ["Portable: cuerpo distinto de los cinco módulos"]


def check_mirror(master, mirror):
    errors, incomplete = [], []
    if master.resolve() == mirror.resolve():
        return ["Maestro y espejo deben ser raíces distintas"], []
    for rel in MIRRORS:
        try:
            if (master / rel).read_bytes() != (mirror / rel).read_bytes():
                errors.append("Espejo distinto: " + rel)
        except OSError:
            incomplete.append("Espejo sin acceso: " + rel)
    try:
        if (master / R3).read_bytes() != (mirror / R5).read_bytes():
            errors.append("Portables R3/R5 no idénticos")
        errors.extend(check_portable(mirror, mirror / R5))
    except (OSError, UnicodeError):
        incomplete.append("Portable R5 sin acceso o ilegible")
    return errors, incomplete


def readme_inventory(text):
    start = text.index("### Árbol completo de archivos")
    end = text.index("</details>", start)
    fenced = re.search(r"\x60{3}text\n(.*?)\n\x60{3}", text[start:end], re.S)
    if fenced is None:
        raise ValueError("No hay árbol detallado en README")
    files, stack = [], []
    for line in fenced.group(1).splitlines()[1:]:
        match = re.fullmatch(r"((?:│   |    )*)(?:├── |└── )(.+?)(?:  # (.*))?", line)
        if not match:
            raise ValueError("Línea del árbol inválida")
        level = len(match[1]) // 4
        label = match[2]
        stack = stack[:level]
        if len(stack) != level or "/" in label.rstrip("/") or label in (".", ".."):
            raise ValueError("Jerarquía del árbol inválida")
        if label.endswith("/"):
            stack.append(label[:-1])
        else:
            if not match[3]:
                raise ValueError("Archivo sin descripción")
            files.append("/".join(stack + [label]))
    return files


def public_files(repo):
    # Include files newly created in a candidate; .git and ignored caches stay out.
    args = ["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    return set(subprocess.check_output(args, timeout=10).decode("utf-8").split("\0")) - {""}


def strip_fenced_code(text):
    """Remove Markdown fenced code blocks respecting fence char (` or ~) and length."""
    out = []
    fence_char = None
    fence_len = 0
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip(" \t")
        if fence_char is None:
            m = re.match(r"^(`{3,}|~{3,})", stripped)
            if m:
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                continue
            out.append(line)
        else:
            m_close = re.match(rf"^({re.escape(fence_char)}{{{fence_len},}})[ \t]*\r?\n?$", stripped)
            if m_close:
                fence_char = None
                fence_len = 0
    return "".join(out)


def check_public(repo):
    errors, incomplete = [], []
    example = repo / "examples/nauscopio"
    profile = repo / "profiles/chatgpt"
    try:
        files = public_files(repo)
        listed = readme_inventory(read_text(repo / "README.md"))
        if len(listed) != len(set(listed)) or set(listed) != files:
            errors.append("README: inventario no coincide con Git (faltantes/extras/duplicados)")
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return errors, ["Inventario público no disponible"]
    except ValueError as exc:
        return [str(exc)], incomplete
    try:
        errors.extend(check_portable(example, example / R3))
        if (example / R3).read_bytes() != (profile / "Directivas-portables-R5.md").read_bytes():
            errors.append("Portables públicos R3/R5 no idénticos")
    except (OSError, UnicodeError):
        incomplete.append("Portables/módulos públicos no disponibles")
    for rel in sorted(files):
        path = repo / rel
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(repo.resolve()):
            errors.append("Archivo inventariado ausente o no regular: " + rel)
            continue
        if not rel.endswith((".md", ".txt")):
            continue
        try:
            text = read_text(path)
        except (OSError, UnicodeError):
            incomplete.append("Documento no disponible: " + rel)
            continue
        stripped = strip_fenced_code(text)
        repo_resolved = repo.resolve()
        for match in re.finditer(r"\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+[^)\n]*)?\)", stripped):
            raw_dest = (match[1] or match[2]).strip()
            dest = unquote(raw_dest.split("#", 1)[0])
            if not dest or dest.startswith(("https://", "http://", "mailto:", "/")):
                continue
            target = ((repo / rel).parent / dest).resolve()
            if not target.is_relative_to(repo_resolved) or not target.exists():
                errors.append("Enlace local sin destino: " + rel)
                continue
            rel_target = target.relative_to(repo_resolved).as_posix()
            if target.is_file():
                if rel_target not in files:
                    errors.append("Enlace local fuera del inventario público: " + rel)
            elif target.is_dir():
                prefix = "" if rel_target == "." else rel_target + "/"
                if not any(f.startswith(prefix) for f in files):
                    errors.append("Enlace local a directorio vacío en inventario público: " + rel)
    return errors, incomplete


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--mirror", type=Path)
    parser.add_argument("--public", type=Path, help="Raíz de un checkout público")
    args = parser.parse_args(argv)
    errors, incomplete = [], []
    try:
        errors.extend(check_portable(args.master, args.master / R3))
    except (OSError, UnicodeError):
        incomplete.append("Maestro/portable R3 sin acceso o ilegible")
    if args.mirror:
        e, i = check_mirror(args.master, args.mirror)
        errors.extend(e); incomplete.extend(i)
    if args.public:
        e, i = check_public(args.public)
        errors.extend(e); incomplete.extend(i)
    for item in errors:
        print("FALLIDO:", item)
    for item in incomplete:
        print("INCOMPLETO:", item)
    if not errors and not incomplete:
        print("VERIFICADO: portable y comprobaciones solicitadas")
    print("Discrepancias:", len(errors), "| incompletas:", len(incomplete))
    return 1 if errors else 2 if incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
