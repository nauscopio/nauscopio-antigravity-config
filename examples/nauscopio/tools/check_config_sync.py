"""Read-only, offline checks of Nauscopio's configuration contract.

No automatic copying or rewriting. Explicitly supply the roots to compare.
Exit 0: requested checks passed, 1: mismatch, 2: incomplete.
"""
import argparse
from functools import cache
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
VERSION = "V11.2.4"
TRA, OPS, EDITION = "V1.0.2", "V1.8", "21-12-2026"
HEADER = (
    f"# NAUSCOPIO — Directivas IA {VERSION} · OPS {OPS} · {EDITION}\n\n"
    f"Fuente maestra: cinco módulos (GOV/COD/CNT {VERSION}, TRA {TRA} y OPS {OPS}) en `.agents/rules/`. Cuerpo íntegro, sin cabeceras de activación de plataforma. Consultar también `docs/regresiones.md` y `README.md` cuando corresponda.\n\n"
)
R3 = f"NAUSCOPIO-Directivas-IA-{VERSION}-R3.md"
R5 = f"NAUSCOPIO-Directivas-IA-{VERSION}-R5.md"
REQUIRED = {R3, "tools/check_ine_series.py", "tools/test_check_ine_series.py",
            "tools/reg36.mjs", "tools/test_blogger.py", "tools/validate_local.py",
            "tools/vendor/acorn-8.19.2/acorn.mjs", "tools/vendor/acorn-8.19.2/LICENSE"}


def read_text(path):
    return path.read_text(encoding="utf-8-sig")


def module_body(text):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S)
    return text.strip()


def check_gov(source):
    head, end, _ = source.partition("\n---\n")
    triggers = re.findall(r"""^(?:trigger|'trigger'|"trigger")[ \t]*:[ \t]*(.*)$""", head, re.M)
    if not end or not head.startswith("---\n") or triggers != ["always_on"]:
        return [f"{RULES[0]}: se esperaba un único trigger: always_on"]
    return []


def check_portable(root, portable, load=read_text):
    text = read_text(portable)
    marker = "\n\n# Gobernanza e Invariantes"
    if marker not in text:
        return ["Portable: falta el comienzo del cuerpo normativo"]
    head = text.split(marker, 1)[0]
    if head + "\n\n" != HEADER:
        return ["Portable: cabecera o revisión distinta de la esperada"]
    expected = HEADER + "\n\n---\n\n".join(module_body(load(root / name)) for name in RULES) + "\n"
    return [] if expected == text else ["Portable: cuerpo distinto de los cinco módulos"]


def check_entry(entry):
    """Only declarations in the visible list count, in their declared order."""
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", strip_fenced_code(read_text(entry)), flags=re.S)
    errors = []
    if not text.partition("\n")[0].endswith(f"({EDITION})"):
        errors.append(f"{entry.name}: fecha esperada {EDITION}")
    groups = (("GOV/COD/CNT", VERSION, MODULES[:3]), ("TRA", TRA, MODULES[3:4]), ("OPS", OPS, MODULES[4:]))
    lines = [part for line in text.splitlines() if line.startswith("- ")
             for part in re.split(r"\. (?=(?:GOV/COD/CNT|TRA|OPS) )", line[2:])]
    for label, version, names in groups:
        rows = [line for line in lines if line.startswith(label + " ")]
        pattern = r",\s*".join(r"(?:\.agents/rules/)?" + re.escape(name) + r"(?: \(\d+[–-]\d+\))?" for name in names)
        if len(rows) != 1 or not re.fullmatch(re.escape(f"{label} {version}: ") + pattern + r"\.?\s*", rows[0]):
            errors.append(f"{entry.name}: se esperaba {label} {version} con {', '.join(names)}")
    return errors


def check_integrity(root, entry, load=read_text, *, check_git=True):
    errors, incomplete = [], []
    try:
        errors.extend(check_entry(entry))
    except (OSError, UnicodeError):
        incomplete.append(f"Entrada ilegible: {entry.name}")
    for path, version in zip(RULES, (VERSION, VERSION, VERSION, TRA, OPS)):
        try:
            source = load(root / path)
            if path == RULES[0]:
                errors.extend(check_gov(source))
            body = module_body(source)
            # TRA declara la versión debajo del título.
            line = body.partition("\n\n")[2].partition("\n")[0] if path == RULES[3] else body.partition("\n")[0]
            if re.findall(r"\bV\d+(?:\.\d+)+\b", line) != [version]:
                errors.append(f"{path}: versión esperada {version}")
        except (OSError, UnicodeError):
            incomplete.append("Módulo ilegible: " + path)
    if not check_git:
        return errors, incomplete
    try:
        cmd = ["git", "-C", str(root), "ls-files", "-tz", "--cached", "--others",
               "--exclude-standard", "--", "tools", R3]
        data = subprocess.check_output(cmd, timeout=10, stderr=subprocess.PIPE).decode()
        files = {row[2:]: row[0] for row in data.split("\0") if row}
        scripts = {p for p in files if p.endswith((".py", ".mjs", ".js"))}
        for path in sorted(REQUIRED | scripts):
            if not (root / path).is_file():
                errors.append("Falta en disco: " + path)
            elif files.get(path) not in ("H", "S"):
                errors.append("Sin seguimiento en Git: " + path)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        incomplete.append("Índice de Git no disponible")
    return errors, incomplete


def check_index(root, entry):
    """Compare Git-normalized sources with the index, without writing objects."""
    if entry.is_symlink():
        return ["La entrada del índice no puede ser un enlace simbólico"], []
    try:
        entry_name = entry.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return ["La entrada debe estar dentro de la raíz para --index"], []
    required = REQUIRED | set(RULES) | {entry_name, "tools/check_config_sync.py",
        "tools/test_check_config_sync.py", ".agents/hooks/stop-check.mjs", "tools/test_stop_check.py"}
    patterns = (entry_name, R3, ".agents", "tools/*.py", "tools/*.js", "tools/*.mjs",
                "tools/vendor/*/LICENSE", "tools/README.md", "tools/requirements.txt",
                "docs/regresiones.md", "docs/generar_portable.py", "SHA256SUMS-ACTIVOS.txt")
    return compare_index(root, required, patterns)


def compare_index(root, required, patterns):
    git = ["git", "--no-optional-locks", "-C", str(root)]
    def output(*args):
        return subprocess.check_output(git + list(args), timeout=15, stderr=subprocess.PIPE).decode()
    try:
        data = output("ls-files", "--stage", "-z", "--", *patterns)
        blobs = {}
        for row in filter(None, data.split("\0")):
            meta, name = row.split("\t", 1)
            mode, oid, stage = meta.split()
            if stage != "0" or mode not in ("100644", "100755"):
                return ["Conflicto o entrada no regular en el índice: " + name], []
            blobs[name] = oid
        errors = ["Ausente del índice: " + p for p in sorted(required - blobs.keys())]
        paths = [p for p in blobs if (root / p).is_file() and not (root / p).is_symlink()]
        errors.extend("Archivo local ausente o no regular: " + p for p in sorted(blobs.keys() - set(paths)))
        if paths:
            ids = output("hash-object", "--", *paths).splitlines()
            errors.extend("Índice distinto del archivo probado: " + p
                          for p, oid in zip(paths, ids, strict=True) if blobs[p] != oid)
        return errors, []
    except (OSError, ValueError, subprocess.SubprocessError):
        return [], ["No se pudo comparar el índice de Git con los archivos locales"]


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


LIST_MARKER = re.compile(r" {0,3}(?:[-+*]|\d{1,9}[.)])(?: {1,4}(?! )| )")
# CommonMark §4.1: a thematic break takes precedence over a list marker.
THEMATIC_BREAK = re.compile(r" {0,3}(?:(?:- *){3,}|(?:\* *){3,}|(?:_ *){3,})")
FENCE_OPEN = re.compile(r" {0,3}(\x60{3,}|~{3,})")


def strip_fenced_code(text):
    """Measure fence indentation relative to the containing list item."""
    out = []
    margins = [0]
    closing = None
    # Markdown lines end only at CR, LF or CRLF. Preserve other Unicode
    # whitespace, which is content even when it follows a potential fence.
    for line in re.findall(r"[^\r\n]*(?:\r\n?|\n)|[^\r\n]+\Z", text):
        expanded = line.rstrip("\r\n").expandtabs(4)
        indent = len(expanded) - len(expanded.lstrip(" "))
        if closing:
            if not expanded.strip(" "):
                continue
            if indent >= margins[-1]:
                if closing.fullmatch(expanded[margins[-1]:].rstrip(" ")):
                    closing = None
                continue
            # A dedent ends the item, including any unclosed fence in it.
            closing = None

        if expanded.strip(" "):
            while indent < margins[-1]:
                margins.pop()
            # A break can only start in the final run of equal bullets and
            # spaces. Avoid rescanning long chains of nested list markers.
            body = expanded.rstrip(" ")
            suffix = len(body.rstrip(" " + body[-1])) if body.endswith(("-", "*")) else len(body)
            while marker := LIST_MARKER.match(expanded, margins[-1]):
                if margins[-1] >= suffix and THEMATIC_BREAK.fullmatch(expanded, margins[-1]):
                    break
                margins.append(marker.end())
        content = expanded[margins[-1]:]
        opening = FENCE_OPEN.match(content)
        if opening:
            fence = opening[1]
            if fence[0] != "\x60" or "\x60" not in content[opening.end():]:
                closing = re.compile(r" {0,3}" + re.escape(fence[0]) + "{%d,}" % len(fence))
                continue
        out.append(line)
    return "".join(out)


MCP_EXAMPLES = {"global/mcp_config.example.json", "examples/nauscopio/tools/mcp-assets-readonly.example.json"}


def filesystem_options(args):
    # Only the filesystem CLI, not a parser for the surrounding shell or npx.
    remaining = iter(args)
    for arg in remaining:
        if arg == "--":
            break
        if arg in ("--read-only-dir", "--transport"):
            next(remaining, None)
        else:
            yield arg


def check_mcp_example(rel, text):
    import json
    def reject_constant(value):
        raise ValueError(value)
    try:
        data = json.loads(text, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        return ["JSON no válido: " + rel]
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict) or not servers:
        return ["Plantilla sin servidores MCP: " + rel]
    for server in servers.values():
        if not isinstance(server, dict) or not any(nonempty(server.get(k)) for k in ("command", "url")):
            return ["Servidor MCP sin comando ni URL: " + rel]
        if rel.endswith("mcp-assets-readonly.example.json"):
            args = server.get("args", [])
            if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
                return ["Argumentos MCP no válidos: " + rel]
            for i, arg in enumerate(args):
                if re.fullmatch(r"@modelcontextprotocol/server-filesystem(?:@.+)?", arg):
                    if not {"--read-only", "--confine-roots"}.issubset(filesystem_options(args[i+1:])):
                        return ["Falta lectura exclusiva o confinamiento en el ejemplo filesystem: " + rel]
    return []


def has_instructions(text, *, skill):
    # AGENTS can open with a thematic break. Only skills use a metadata block.
    # Keep Unicode separators inside the physical line, including fence tails.
    lines = re.split(r"\r\n?|\n", text)
    if skill and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                lines = lines[i+1:]
                break

    closing = None
    comment = False
    for raw in lines:
        line = raw.expandtabs(4)
        if closing:
            # Lists continue with indentation. Extra quote or list markers
            # inside the example are literal, not part of the closing fence.
            if nested:
                continuation = re.match(r"(?: *>)* *", line)
                if continuation[0].count(">") > quote_depth:
                    continue
                line = line[continuation.end():]
            if closing.fullmatch(line.rstrip(" ")):
                closing = None
            continue

        prefix = re.match(r" *(?:(?:[-+*]|[0-9]{1,9}[.)]) +|> *)*", line)
        line = line[prefix.end():]
        if not comment:
            opening = FENCE_OPEN.match(line)
            if opening:
                fence = opening[1]
                if fence[0] != "\x60" or "\x60" not in line[opening.end():]:
                    nested = bool(prefix[0].strip())
                    quote_depth = prefix[0].count(">")
                    closing = re.compile(r" {0,3}" + re.escape(fence[0]) + "{%d,}" % len(fence))
                    continue

        # Comment delimiters in examples and fences in comments are literal.
        if comment:
            _, end, line = line.partition("-->")
            if not end:
                continue
            comment = False
        line = re.sub(r"<!--.*?-->", "", line)
        line, start, _ = line.partition("<!--")
        comment = bool(start)
        line = line.strip(" ")
        if line.strip() and line not in ("-", "*", "+") and not THEMATIC_BREAK.fullmatch(line):
            if not re.match(r"^#{1,6}(?:\s|$)", line):
                return True
    return False


def public_config_index(repo, files):
    selected = {name for name in files if "skills" in name.split("/")[:-1]
                or name in MCP_EXAMPLES or Path(name).name in {"AGENTS.md", "AGENTS.override.md"}}
    if not selected:
        return [], []
    # Filenames from Git are data, never wildcard patterns.
    return compare_index(repo, selected, [":(literal)" + name for name in sorted(selected)])


def check_public(repo, master=None, *, check_git_index=False):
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
    required = {f"examples/nauscopio/{name}" for name in (*RULES, R3)}
    required.add("profiles/chatgpt/Directivas-portables-R5.md")
    absent = required - (files & set(listed))
    errors.extend("Falta en el inventario público: " + name for name in sorted(absent))
    repo_resolved = repo.resolve()
    invalid = set()
    for rel in sorted(files):
        path = repo / rel
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(repo_resolved):
            errors.append("Archivo inventariado ausente o no regular: " + rel)
            invalid.add(rel)
            continue
        if rel not in MCP_EXAMPLES and not rel.endswith((".md", ".txt")):
            continue
        try:
            text = read_text(path)
        except (OSError, UnicodeError):
            incomplete.append("Documento no disponible: " + rel)
            continue
        if rel in MCP_EXAMPLES:
            errors.extend(check_mcp_example(rel, text))
            continue
        if (path.name in {"SKILL.md", "AGENTS.md", "AGENTS.override.md"}
                and not has_instructions(text, skill=path.name == "SKILL.md")):
            errors.append("Documento sin instrucciones: " + rel)
        stripped = strip_fenced_code(text)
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
    if check_git_index and not invalid:
        e, i = public_config_index(repo, files)
        errors.extend(e)
        incomplete.extend(i)
    if not absent and not (required & invalid):
        try:
            load = cache(read_text)
            errors.extend(check_gov(load(example / RULES[0])))
            errors.extend(check_portable(example, example / R3, load))
            published = (example / R3).read_bytes()
            if published != (profile / "Directivas-portables-R5.md").read_bytes():
                errors.append("Portables públicos R3/R5 no idénticos")
            if master is not None and published != (master / R3).read_bytes():
                errors.append("El R3 público difiere del maestro")
        except (OSError, UnicodeError):
            incomplete.append(f"No se pudo cotejar {R3} con los módulos públicos y R5")
    else:
        incomplete.append("Cotejo de portables pendiente por inventario público incompleto")
    return errors, incomplete


CANDIDATE_FILES = (
    ".agents/skills/controlled-experiment/SKILL.md",
    ".agents/skills/controlled-experiment/references/plantilla-experimento.md",
    ".agents/skills/nauscopio-audit-report/SKILL.md",
    ".agents/skills/nauscopio-editorial/SKILL.md",
    ".agents/skills/nauscopio-editorial/correcciones-estilo.md",
    ".agents/skills/nauscopio-frontend-design/SKILL.md",
    ".agents/skills/nauscopio-frontend-design/references/pruebas-visuales.md",
    ".agents/skills/nauscopio-on-steroids/SKILL.md",
    ".agents/skills/nauscopio-on-steroids/references/continuidad-y-aislamiento.md",
    ".agents/skills/nauscopio-on-steroids/references/modelos-y-disponibilidad.md",
    ".agents/skills/nauscopio-on-steroids/references/revision-y-trabajadores.md",
    ".agents/skills/nauscopio-on-steroids/references/validacion-y-evidencias.md",
    ".agents/skills/nauscopio-release/SKILL.md",
    ".agents/skills/nauscopio-translate/SKILL.md",
    "referencias-codex/skills/adversarial-review/SKILL.md",
    "referencias-codex/skills/chatgpt-second-opinion/SKILL.md",
    "referencias-codex/skills/deep-research/SKILL.md",
    "referencias-codex/skills/gemini-frontend-design/LICENSE",
    "referencias-codex/skills/gemini-frontend-design/PROVENANCE.md",
    "referencias-codex/skills/gemini-frontend-design/SKILL.md",
    "referencias-codex/skills/socratic-tutor/SKILL.md",
    "referencias-codex/skills/spec-delivery/SKILL.md",
    "referencias-codex/skills/swarm-protocol/SKILL.md",
    "referencias-codex/skills/verify-readonly/SKILL.md",
)


EVENTS = ("PreToolUse", "PostToolUse", "SessionStart", "PermissionRequest",
          "SubagentStart", "SubagentStop")


def check_registry(text):
    from collections import Counter
    ids = re.findall(r"^ {0,3}(?:\|[ \t]*|#{1,6}[ \t]+)\x60?(REG-\d+)\b",
                     strip_fenced_code(text), re.M)
    counts = Counter(ids)
    errors = [f"Identificador repetido: {key}" for key, n in counts.items() if n > 1]
    for key in ("REG-35", "REG-36"):
        if key not in counts:
            errors.append("Falta " + key)
    return errors


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def commands_ok(items):
    return isinstance(items, list) and bool(items) and all(
        isinstance(item, dict) and item.get("type") == "command"
        and nonempty(item.get("command"))
        and type(item.get("timeout")) is int and item["timeout"] > 0
        for item in items)


def check_descriptor(name, data, notes):
    if not isinstance(data, dict):
        return False
    if name.endswith("/agents-hooks.json.txt"):
        stop = data.get("nauscopio-stop-check")
        if not isinstance(stop, dict) or type(stop.get("enabled")) is not bool:
            return False
        if not commands_ok(stop.get("Stop")):
            return False
        if not stop["enabled"]:
            notes.append("Stop deshabilitado en el descriptor archivado")
        return True
    events = data.get("hooks")
    if not isinstance(events, dict) or not set(EVENTS).issubset(events):
        return False
    for groups in events.values():
        if not isinstance(groups, list) or not groups:
            return False
        for group in groups:
            if not (isinstance(group, dict) and nonempty(group.get("matcher"))
                    and commands_ok(group.get("hooks"))):
                return False
    return True


def candidate_checks(root, notes=None):
    import json
    import tomllib
    errors, incomplete = [], []
    if notes is None:
        notes = []
    expected = set(CANDIDATE_FILES)
    actual = {p.relative_to(root).as_posix()
              for folder in (".agents/skills", "referencias-codex/skills")
              for p in (root / folder).rglob("*") if p.is_file()}
    for name in sorted(expected ^ actual):
        errors.append("Inventario de skills distinto: " + name)
    for name in sorted(actual & expected):
        path = root / name
        try:
            body = read_text(path)
            if path.name == "SKILL.md":
                header = body.split("---", 2)
                if (len(header) != 3 or header[0] or
                        "name: " + path.parent.name not in header[1].splitlines() or
                        not re.search(r"^description:\s*\S", header[1], re.M)):
                    errors.append("Cabecera de skill: " + name)
            for link in re.findall(r"\]\(([^)]+)\)", body):
                if ":" not in link and not (path.parent / link.split("#")[0]).exists():
                    errors.append("Referencia local ausente en " + name)
        except (OSError, UnicodeError):
            incomplete.append(name)
    for name in ("entrada-original.md", "referencias-codex/nauscopio-SKILL.md.txt", "referencias-codex/codex-config.toml.txt",
                 "referencias-codex/codex-hooks.json.txt", "referencias-codex/agents-hooks.json.txt"):
        try:
            text = read_text(root / name)
            if name.endswith(".json.txt"):
                data = json.loads(text)
                if not check_descriptor(name, data, notes):
                    errors.append("Descriptor incompleto: " + name)
            elif name.endswith(".toml.txt"):
                if not nonempty(tomllib.loads(text).get("developer_instructions")):
                    errors.append("Faltan instrucciones: " + name)
            elif name.endswith("SKILL.md.txt"):
                if not text.startswith("---\nname: nauscopio\n"):
                    errors.append("Adaptador local inválido")
            elif not all(v in text for v in (VERSION, TRA, OPS, *MODULES)):
                errors.append("Entrada desactualizada: " + name)
        except OSError:
            incomplete.append(name)
        except (ValueError, AttributeError):
            errors.append("Formato inválido: " + name)
    return errors, incomplete


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--mirror", type=Path)
    parser.add_argument("--public", type=Path, help="Raíz de un checkout público")
    parser.add_argument("--candidate", action="store_true", help="Entrada propuesta, inventario del taller y adaptadores archivados")
    parser.add_argument("--integrity", nargs="?", const="", metavar="ENTRADA",
                        help="Contrastar fecha, versiones y archivos necesarios en Git")
    parser.add_argument("--entry-only", type=Path, metavar="ENTRADA", help="Validar la entrada sin exigir Git")
    parser.add_argument("--index", action="store_true", help="Añadir integridad y cotejo de contenido con el índice de Git")
    args = parser.parse_args(argv)
    print("Normativa: cinco módulos, R3 y registro de regresiones")
    if args.public:
        print("Skills públicas: control parcial del cuerpo solicitado, sin activación")
    print("Adaptadores y skills del taller:", "estructura local, sin activación" if args.candidate else "NO EJECUTADO")
    print("Distribución | espejo:", "solicitado" if args.mirror else "NO EJECUTADO",
          "| público:", "solicitado" if args.public else "NO EJECUTADO")
    errors, incomplete = [], []
    # Compartir la misma lectura solo durante esta invocación.
    load = cache(read_text)
    try:
        errors.extend(check_portable(args.master, args.master / R3, load))
    except (OSError, UnicodeError):
        incomplete.append("Maestro/portable R3 sin acceso o ilegible")
    try:
        errors.extend(check_registry(read_text(args.master / "docs/regresiones.md")))
    except (OSError, UnicodeError):
        incomplete.append("Registro de regresiones ilegible")
    if args.integrity is not None or args.index or args.candidate:
        default = "entrada-propuesta.md" if args.candidate else "AGENTS.md"
        entry = Path(args.integrity) if args.integrity else args.master / default
        check_git = args.integrity is not None or args.index
        print("Entrada:", entry, "| seguimiento Git:", "solicitado" if check_git else "NO EJECUTADO")
        e, i = check_integrity(args.master, entry, load, check_git=check_git)
        errors.extend(e); incomplete.extend(i)
        if args.index:
            print("Comparación con el contenido del índice de Git solicitada")
            e, i = check_index(args.master, entry)
            errors.extend(e); incomplete.extend(i)
    elif not args.entry_only:
        try:
            errors.extend(check_gov(load(args.master / RULES[0])))
        except (OSError, UnicodeError):
            incomplete.append("Cabecera de GOV ilegible")
    if args.entry_only:
        print("Entrada explícita:", args.entry_only)
        e, i = check_integrity(args.master, args.entry_only, load, check_git=False)
        errors.extend(e); incomplete.extend(i)
    if args.candidate:
        notes = []
        e, i = candidate_checks(args.master, notes)
        for note in notes:
            print("AVISO:", note)
        errors.extend(e)
        incomplete.extend(i)
    if args.mirror:
        e, i = check_mirror(args.master, args.mirror)
        errors.extend(e); incomplete.extend(i)
    if args.public:
        e, i = check_public(args.public, args.master, check_git_index=args.index)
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
