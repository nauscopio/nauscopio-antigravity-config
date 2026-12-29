"""Check the local Nauscopio DESIGN.md contract; no writes or network.

Deliberately narrow: quoted JSON scalars/numbers in indented YAML mappings,
selected flat CSS rules and the four documented source fingerprints.
Not a general YAML/CSS parser, Google's linter or a browser audit.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys


DESIGN = "DESIGN.md"
SKILL = ".agents/skills/nauscopio-frontend-design/SKILL.md"
VISUAL_TESTS = ".agents/skills/nauscopio-frontend-design/references/pruebas-visuales.md"
MIRROR_FILES = (DESIGN, SKILL, VISUAL_TESTS)
ASSETS = {"report-core.min.css", "portada.css", "portada.min.css", "initP52.js"}
LAYOUT = {"max", "aside", "gap", "radius", "scroll-margin"}
TOKEN_ROW = re.compile(
    r"^\|\s*\x60(assets/v[0-9.]+/[\w.-]+)\x60\s*\|\s*"
    r"\x60([0-9a-f]{64})\x60\s*\|\s*$", re.M
)
YAML_LINE = re.compile(r"( *)([A-Za-z0-9][A-Za-z0-9_-]*):(?: (.+))?")
REF = re.compile(r"\{([A-Za-z0-9_.-]+)\}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_frontmatter(document):
    """Parse only the canonical mapping subset used here, fail on ambiguity."""
    lines = document.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("Missing YAML front matter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("Unclosed YAML front matter") from exc
    tree = {}
    stack = [tree]
    for number, line in enumerate(lines[1:end], 2):
        if not line.strip():
            continue
        match = YAML_LINE.fullmatch(line)
        if not match:
            raise ValueError(f"Unsupported YAML line {number}")
        spaces, key, raw = match.groups()
        depth = len(spaces) // 2
        if len(spaces) % 2 or depth >= len(stack):
            raise ValueError(f"Invalid indentation on line {number}")
        stack = stack[:depth + 1]
        parent = stack[-1]
        if key in parent:
            raise ValueError(f"Duplicate YAML key on line {number}: {key}")
        if raw is None:
            parent[key] = {}
            stack.append(parent[key])
        else:
            try:
                value = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Use quoted strings or numbers on line {number}") from exc
            if type(value) not in (str, int, float) or (isinstance(value, float) and not math.isfinite(value)):
                raise ValueError(f"Unsupported scalar on line {number}")
            parent[key] = value

    def nonempty(mapping):
        return bool(mapping) and all(
            nonempty(v) if isinstance(v, dict) else True for v in mapping.values()
        )

    if not nonempty(tree):
        raise ValueError("Empty YAML mapping")
    return tree


def lookup(tree, path):
    node = tree
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            raise ValueError(f"Missing token: {path}")
        node = node[part]
    return node


class _ValidationTree(dict):
    """Mark a private lookup root whose expanded mappings are only read."""


def resolve(tree, value, trail=()):
    if isinstance(value, dict):
        if type(tree) is _ValidationTree and len(value) > 1:
            # Siblings share the same trail and stack depth. Never reuse a
            # result from another mapping, even if the target path matches.
            siblings = {}
            return {
                k: (siblings[v] if v in siblings else siblings.setdefault(v, resolve(tree, v, trail)))
                if type(v) is str and v.startswith("{") else resolve(tree, v, trail)
                for k, v in value.items()
            }
        return {k: resolve(tree, v, trail) for k, v in value.items()}
    if not isinstance(value, str):
        return value
    match = REF.fullmatch(value)
    if not match:
        return value
    path = match[1]
    if path in trail:
        raise ValueError(f"Circular token reference: {path}")
    return resolve(tree, lookup(tree, path), (*trail, path))


def normalized(value):
    # The fingerprints separately catch byte-level changes. Ignore whitespace
    # around comma-separated values, keep significant word boundaries, and
    # preserve case inside CSS custom property names (--foo).
    value = str(value).strip().removesuffix("!important").rstrip()
    compact = re.sub(r"\s*,\s*", ",", re.sub(r"\s+", " ", value))
    parts = re.split(r"(--[A-Za-z0-9_-]+)", compact)
    return "".join(part if part.startswith("--") else part.lower() for part in parts)


def css_rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        selector = re.sub(r"\s*,\s*", ",", selector.strip())
        props = {}
        for declaration in body.split(";"):
            key, sep, value = declaration.partition(":")
            if sep:
                props[key.strip()] = value.strip()
        yield selector, props


def check_tokens(document, tree, css):
    errors = []
    rules = list(css_rules(css))
    root = _ValidationTree(tree) if type(tree) is dict else tree
    resolved = resolve(root, tree)

    def equal(label, documented, actual):
        if normalized(documented) != normalized(actual):
            errors.append(f"{label}: DESIGN={documented!r}; CSS={actual!r}")

    def token(path):
        return lookup(resolved, path)

    def property_values(selector, prop):
        return {normalized(p[prop]) for s, p in rules if s == selector and prop in p}

    def property_value(selector, prop, path):
        values = property_values(selector, prop)
        expected = normalized(token(path))
        if values != {expected}:
            errors.append(f"{path}: expected {expected!r}; {selector} {prop}={sorted(values)}")

    if tree.get("version") != "alpha" or tree.get("name") != "Nauscopio":
        errors.append("Unexpected DESIGN schema version/name")

    groups = (
        ("dark", "#p52-report"),
        ("light", "#p52-report.light"),
        ("print", "#p52-report,#p52-report.light"),
    )
    base = None
    for group, selector in groups:
        matches = [p for s, p in rules if s == selector and "--p52-bg" in p]
        if len(matches) != 1:
            errors.append(f"{group}: expected exactly one root token block; found {len(matches)}")
            continue
        declarations = {k[6:]: v for k, v in matches[0].items() if k.startswith("--p52-")}
        if group == "dark":
            base = declarations
        expected = {k: v for k, v in declarations.items() if k not in LAYOUT}
        documented = token(f"colors.{group}")
        if not isinstance(documented, dict):
            raise ValueError(f"colors.{group} must be a mapping")
        for missing in sorted(expected.keys() - documented.keys()):
            errors.append(f"colors.{group}.{missing}: missing documented CSS token")
        for extra in sorted(documented.keys() - expected.keys()):
            errors.append(f"colors.{group}.{extra}: no corresponding CSS declaration")
        for key in sorted(expected.keys() & documented.keys()):
            equal(f"colors.{group}.{key}", documented[key], expected[key])

    if base is not None:
        for path, key in (
            ("spacing.max", "max"), ("spacing.gap", "gap"),
            ("spacing.scroll-margin", "scroll-margin"), ("rounded.card", "radius")
        ):
            equal(path, token(path), base.get(key))
        aside = base.get("aside")
        if not aside or f"\x60--p52-aside: {aside}\x60" not in document:
            errors.append("Missing or stale fluid --p52-aside expression")
        equal("colors.primary", token("colors.primary"), base.get("orange"))

    gap = property_values("#p52-report", "--p52-gap")
    if gap != {normalized(token("spacing.gap")), normalized(token("spacing.gap-medium"))}:
        errors.append(f"Unexpected --p52-gap declarations: {sorted(gap)}")

    property_value("#p52-report.light a", "color", "colors.light-text.link")
    for color in ("green", "blue", "purple", "yellow", "red", "cyan", "teal", "pink", "slate"):
        property_value(f"#p52-report.light .chip.{color}", "color", f"colors.light-text.{color}")
    for selector in ("#p52-report.light .badge", "#p52-report.light .chip.orange"):
        if property_values(selector, "color") != {"var(--p52-orange-light)"}:
            errors.append(f"{selector}: changed orange text declaration")
    equal("colors.light-text.orange", token("colors.light-text.orange"), token("colors.dark.orange-light"))

    chart = "#p52-report .na-chart-svg,#p52-report .na-chart-unified"
    property_value(chart, "background", "colors.chart.surface")
    property_value(chart, "color", "colors.chart.text")
    property_value(chart, "border-radius", "rounded.chart")
    property_value(chart, "font-family", "typography.chart.fontFamily")
    property_value("#p52-report .na-chart-svg text,#p52-report .na-fig text", "fill", "colors.chart.text")
    property_value("#p52-report .na-chart-svg .axis,#p52-report .na-fig .axis", "stroke", "colors.chart.axis")

    for selector, prefix, properties in (
        ("#p52-report", "typography.body", (("font-family", "fontFamily"), ("line-height", "lineHeight"), ("letter-spacing", "letterSpacing"))),
        ("#p52-report .h1", "typography.h1", (("font-weight", "fontWeight"), ("line-height", "lineHeight"), ("letter-spacing", "letterSpacing"))),
        ("#p52-report .h1sub", "typography.subtitle", (("font-size", "fontSize"), ("font-weight", "fontWeight"), ("line-height", "lineHeight"))),
        ("#p52-report .badge", "typography.badge", (("font-size", "fontSize"), ("font-weight", "fontWeight"), ("letter-spacing", "letterSpacing"))),
        ("#p52-report .cap", "typography.caption", (("font-size", "fontSize"), ("line-height", "lineHeight"))),
        ("#p52-report :is(.mono,.diag,.chip)", "typography.mono", (("font-family", "fontFamily"),)),
    ):
        for prop, field in properties:
            property_value(selector, prop, f"{prefix}.{field}")
    property_value("#p52-report .badge", "border-radius", "rounded.badge")
    if normalized(token("rounded.report")) not in property_values("#p52-report", "border-radius"):
        errors.append("rounded.report: root radius not found")
    chart_font = normalized(f"{token('typography.chart.fontSize')} {token('typography.chart.fontFamily')}")
    if property_values("#p52-report .na-chart-svg text,#p52-report .na-fig text", "font") != {chart_font}:
        errors.append("typography.chart: changed text font declaration")

    # These component aliases must not point at a different, otherwise valid token.
    for path, target in (
        ("components.header-dark.backgroundColor", "colors.dark.card"),
        ("components.header-light.backgroundColor", "colors.light.card"),
        ("components.header-dark.rounded", "rounded.card"),
        ("components.header-light.rounded", "rounded.card"),
        ("components.badge-dark.textColor", "colors.dark.orange"),
        ("components.badge-light.textColor", "colors.light-text.orange"),
        ("components.badge-dark.rounded", "rounded.badge"),
        ("components.badge-light.rounded", "rounded.badge"),
        ("components.chart-technical.backgroundColor", "colors.chart.surface"),
        ("components.chart-technical.textColor", "colors.chart.text"),
        ("components.chart-technical.rounded", "rounded.chart"),
    ):
        raw_alias = lookup(tree, path)
        if raw_alias != f"{{{target}}}":
            errors.append(f"{path}: expected alias '{{{target}}}'; got {raw_alias!r}")
        equal(path, token(path), token(target))
    for component in ("badge-dark", "badge-light"):
        raw_typo = lookup(tree, f"components.{component}.typography")
        if raw_typo != "{typography.badge}" or token(f"components.{component}.typography") != token("typography.badge"):
            errors.append(f"components.{component}.typography: wrong typography mapping")
    for selector, prop, expected in (
        ("#p52-report .header", "background", "var(--p52-card)"),
        ("#p52-report .header", "border-radius", "var(--p52-radius)"),
        ("#p52-report .badge", "color", "var(--p52-orange)"),
    ):
        if property_values(selector, prop) != {expected}:
            errors.append(f"{selector}: changed {prop} declaration")

    # Guard the fluid values kept in prose because they are not alpha dimensions.
    for selector, exprs in (
        ("#p52-report", {"clamp(.84rem, .875rem + .15vw, .94rem)"}),
        ("#p52-report .h1", {"clamp(22px, 2.4vw, 28px)", "clamp(18px, 4.5vw, 22px)"}),
    ):
        values = property_values(selector, "font-size")
        for expr in sorted(exprs):
            if normalized(expr) not in values or f"\x60{expr}\x60" not in document:
                errors.append(f"Missing or stale fluid font-size: {selector} {expr}")
    return errors


def check(master, mirror=None):
    """Return (discrepancies, incomplete checks); do not change either root."""
    errors, incomplete = [], []
    try:
        document = (master / DESIGN).read_text(encoding="utf-8-sig")
    except OSError as exc:
        return errors, [f"{DESIGN}: {exc}"]
    except UnicodeError as exc:
        return [f"{DESIGN}: invalid UTF-8: {exc}"], incomplete
    try:
        tree = parse_frontmatter(document)
        resolve(_ValidationTree(tree), tree)
    except ValueError as exc:
        return [f"{DESIGN}: {exc}"], incomplete

    rows = TOKEN_ROW.findall(document)
    by_name = {}
    for rel, digest in rows:
        name = Path(rel).name
        if name in by_name:
            errors.append(f"Duplicate source fingerprint: {name}")
        by_name[name] = (rel, digest)
    if set(by_name) != ASSETS:
        errors.append(f"Source inventory mismatch: missing={sorted(ASSETS-set(by_name))}; extra={sorted(set(by_name)-ASSETS)}")

    # Read the current master inventory, not a hardcoded version number.
    try:
        inventory = (master / "README.md").read_text(encoding="utf-8-sig")
        entries = re.findall(r"^\|\s*\x60(v[0-9.]+/[\w.-]+)\x60\s*\|", inventory, re.M)
        for name in ("report-core.min.css", "portada.min.css", "initP52.js"):
            matches = [f"assets/{p}" for p in entries if Path(p).name == name]
            if len(matches) != 1:
                incomplete.append(f"README: expected one current inventory row for {name}")
            elif name in by_name and by_name[name][0] != matches[0]:
                errors.append(f"{name}: DESIGN path differs from README inventory")
        if "portada.css" in by_name and "portada.min.css" in by_name:
            if Path(by_name["portada.css"][0]).parent != Path(by_name["portada.min.css"][0]).parent:
                errors.append("portada.css and portada.min.css version directories differ")
    except (OSError, UnicodeError) as exc:
        incomplete.append(f"README inventory: {exc}")

    source_data = {}
    for name in sorted(ASSETS & set(by_name)):
        rel, digest = by_name[name]
        try:
            data = (master / rel).read_bytes()
            source_data[name] = data
            if sha256(data) != digest:
                errors.append(f"SHA-256 mismatch: {rel}; actual={sha256(data)}")
        except OSError as exc:
            incomplete.append(f"{rel}: {exc}")

    if "report-core.min.css" in source_data:
        try:
            errors.extend(check_tokens(document, tree, source_data["report-core.min.css"].decode("utf-8-sig")))
        except UnicodeError as exc:
            incomplete.append(f"Token comparison: {exc}")
        except (ValueError, TypeError) as exc:
            errors.append(f"Invalid token mapping: {exc}")

    if mirror is not None:
        if master.resolve() == mirror.resolve():
            errors.append("Mirror must be a different root")
        else:
            for rel in MIRROR_FILES:
                try:
                    if (master / rel).read_bytes() != (mirror / rel).read_bytes():
                        errors.append(f"Mirror differs: {rel}")
                except OSError as exc:
                    incomplete.append(f"Mirror {rel}: {exc}")
    return errors, incomplete


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--mirror", type=Path, help="Optional Chat On Steroids root")
    args = parser.parse_args(argv)
    errors, incomplete = check(args.master, args.mirror)
    for item in errors:
        print(f"FALLIDO: {item}")
    for item in incomplete:
        print(f"INCOMPLETO: {item}")
    if not errors and not incomplete:
        print("VERIFICADO: DESIGN tokens, local source fingerprints and README inventory"
              + ("; 3 mirror files byte-identical" if args.mirror else ""))
    print(f"Discrepancies: {len(errors)}; incomplete: {len(incomplete)}")
    return 1 if errors else 2 if incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
