"""Comprobaciones estáticas de archivos locales de Nauscopio, sin red."""

import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote
from xml.etree import ElementTree


SVG_NS = "{http://www.w3.org/2000/svg}"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img",
    "input", "link", "meta", "param", "source", "track", "wbr",
})
FRAGMENT_URL = re.compile(r"""url\(\s*['"]?#([^\s'")]+)['"]?\s*\)""")
JSDELIVR_UNPINNED = re.compile(r"cdn\.jsdelivr\.net/[^\s\"'<>]*@(?:main|latest)(?:[/?#\"'\s]|$)", re.IGNORECASE)
JSDELIVR_NAUSCOPIO = re.compile(r"cdn\.jsdelivr\.net/gh/nauscopio/nauscopio-assets@([^/?#\"'\s<>]+)", re.IGNORECASE)
FULL_SHA = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)
AFFILIATE_OR_UTM = re.compile(r"(?:\?|&)(?:tag=|utm_)", re.IGNORECASE)
DRAFT_TODO = re.compile(r"\bTODO\b")
DRAFT_PENDING = re.compile(r"pendiente de redactar", re.IGNORECASE)
XML_LINE_COMMENT = re.compile(r"(?:^|[\s;])//")
URL_SCHEME = re.compile(r"https?://", re.IGNORECASE)
EMBARGO_MARKERS = ("DESCOMENTAR AL PUBLICAR", "UNCOMMENT WHEN PUBLISHING")
PRIVATE_PATH = re.compile(
    r"(?:"
    r"file:///[A-Za-z]:/[^\s\"'<>`]+"
    r"|(?<![A-Za-z0-9_])[A-Za-z]:[\\/]+Users[\\/]+(?!<|&lt;|tu-|your-|usuario\b|user\b)[^\s\"'<>`]+"
    r"|(?<![A-Za-z0-9_])/(?:Users|home)/(?!<|&lt;|tu-|your-|usuario\b|user\b)[A-Za-z0-9._-]+/"
    r")",
    re.IGNORECASE,
)


def check_jsdelivr(text, findings):
    for match in JSDELIVR_UNPINNED.finditer(text):
        findings.append(f"GOV-04: URL jsDelivr sin SHA completo ({match.group(0).strip()})")
    for match in JSDELIVR_NAUSCOPIO.finditer(text):
        ref = match.group(1)
        if ref.lower() not in ("main", "latest") and not FULL_SHA.match(ref):
            findings.append(f"GOV-04: URL jsDelivr de nauscopio-assets sin SHA de 40 caracteres ({match.group(0).strip()})")


def check_private_paths(text, findings):
    seen = set()
    for match in PRIVATE_PATH.finditer(text):
        hit = match.group(0).strip()
        if hit not in seen:
            seen.add(hit)
            findings.append(f"GOV-10: posible ruta local privada ({hit})")


def css_delimiters(code):
    """Balance léxico de {}, () y [] en CSS; omite cadenas, escapes y comentarios."""
    stack = []
    pairs = {"}": "{", ")": "(", "]": "["}
    quote = None
    comment = False
    index = 0
    length = len(code)
    while index < length:
        char = code[index]
        if comment:
            if code.startswith("*/", index):
                comment = False
                index += 2
            else:
                index += 1
            continue
        if quote:
            if char == "\\":
                index += 2
                continue
            if char == quote:
                quote = None
            index += 1
            continue
        if code.startswith("/*", index):
            comment = True
            index += 2
            continue
        if char in "\"'":
            quote = char
        elif char == "\\":
            index += 2
            continue
        elif char in "{([":
            stack.append(char)
        elif char in "})]":
            if not stack or stack.pop() != pairs[char]:
                return f"cierre {char!r} fuera de orden en posición {index}"
        index += 1
    if quote or comment:
        return "cadena o comentario sin cerrar"
    return f"delimitadores sin cerrar: {''.join(stack)}" if stack else None


class SvgChecks:
    def __init__(self):
        self.ids = Counter()
        self.svg_ids = set()
        self.references = set()
        self.findings = []

    def inspect(self, tag, attrs, in_svg):
        identifier = attrs.get("id")
        if identifier:
            self.ids[identifier] += 1
            if in_svg:
                self.svg_ids.add(identifier)
        if not in_svg:
            return
        if tag == "svg" and attrs.get("height", "").lower() == "auto":
            self.findings.append('REG-03: SVG con height="auto"')
        for name, value in attrs.items():
            if name in ("href", "xlink:href", XLINK_HREF) and value.startswith("#"):
                self.references.add(value[1:])
            if name in ("aria-labelledby", "aria-describedby"):
                self.references.update(value.split())
            self.references.update(FRAGMENT_URL.findall(value))

    def results(self):
        for identifier in sorted(self.svg_ids):
            if self.ids[identifier] > 1:
                self.findings.append(f"REG-22: ID SVG duplicado: {identifier}")
        for identifier in sorted(self.references - self.ids.keys()):
            self.findings.append(f"REG-22: referencia SVG sin destino: #{identifier}")
        return self.findings


class HtmlChecksParser(HTMLParser):
    def __init__(self, checks):
        super().__init__()
        self.checks = checks
        self.svg_depth = 0
        self.svg_count = 0
        self.in_script = False
        self.in_style = False
        self.in_json_ld = False
        self.in_inline_js = False
        self.json_ld_chunks = []
        self.js_chunks = []
        self.inline_js_blocks = []
        self.style_chunks = []
        self.style_line = 0
        self.anchor_targets = []
        self.aria_targets = []
        self.tag_stack = []
        self.img_srcs = []
        self.json_ld_objects = []
        self.root_lang = None
        self.h1_count = 0

    def handle_starttag(self, tag, attrs):
        attr_map = {key.lower(): (value or "") for key, value in attrs}
        line = self.getpos()[0]

        if tag == "html" and attr_map.get("lang") and not self.root_lang:
            self.root_lang = attr_map["lang"].strip().lower()
        if attr_map.get("id") == "p52-report" and attr_map.get("lang"):
            self.root_lang = attr_map["lang"].strip().lower()
        if tag == "h1":
            self.h1_count += 1

        if tag == "svg":
            self.svg_depth += 1
            self.svg_count += 1
        elif tag == "script":
            self.in_script = True
            script_type = attr_map.get("type", "").strip().lower()
            if script_type == "application/ld+json":
                self.in_json_ld = True
                self.json_ld_chunks = []
            elif script_type in ("", "text/javascript", "application/javascript", "module") and not attr_map.get("src"):
                self.in_inline_js = True
                self.js_chunks = []
        elif tag == "style":
            self.in_style = True
            self.style_chunks = []
            self.style_line = line

        self.checks.inspect(tag, attr_map, self.svg_depth > 0)

        if self.svg_depth == 0:
            for attr in ("aria-labelledby", "aria-describedby", "aria-controls"):
                if attr_map.get(attr):
                    self.aria_targets.extend(attr_map[attr].split())

        if tag == "img":
            src = attr_map.get("src", "").strip()
            self.img_srcs.append(src)
            if not src or src.lower() in ("null", "undefined"):
                self.checks.findings.append("COD-03: <img> sin src válido")
            if "alt" not in attr_map:
                self.checks.findings.append("COD-03: <img> sin atributo alt")
        elif tag == "a":
            href = attr_map.get("href", "").strip()
            if href.startswith("#") and len(href) > 1:
                self.anchor_targets.append(unquote(href[1:]))
            if attr_map.get("target", "").lower() == "_blank":
                rel_tokens = set(attr_map.get("rel", "").lower().split())
                if "noopener" not in rel_tokens:
                    self.checks.findings.append('CNT-06: <a target="_blank"> sin rel="noopener"')
            if AFFILIATE_OR_UTM.search(href):
                self.checks.findings.append(f"CNT-01: enlace con parámetro promocional o referido ({href})")

        if tag not in VOID_TAGS:
            self.tag_stack.append((tag, line))

    def handle_startendtag(self, tag, attrs):
        line = self.getpos()[0]
        in_svg = self.svg_depth > 0 or tag == "svg"
        if tag not in VOID_TAGS and not in_svg:
            self.checks.findings.append(f"COD-03: autocierre HTML no admitido <{tag}/> (L{line})")
        self.handle_starttag(tag, attrs)
        self._pop_tag(tag, line)
        if tag == "svg" and self.svg_depth:
            self.svg_depth -= 1

    def _pop_tag(self, tag, line):
        if tag in VOID_TAGS:
            return
        if self.tag_stack and self.tag_stack[-1][0] == tag:
            self.tag_stack.pop()
            return
        self.checks.findings.append(f"COD-03: cierre </{tag}> fuera de orden (L{line})")
        for index in range(len(self.tag_stack) - 1, -1, -1):
            if self.tag_stack[index][0] == tag:
                del self.tag_stack[index:]
                break

    def handle_endtag(self, tag):
        line = self.getpos()[0]
        if tag == "svg" and self.svg_depth:
            self.svg_depth -= 1
        elif tag == "script":
            if self.in_json_ld:
                raw = "".join(self.json_ld_chunks).strip()
                if raw:
                    try:
                        self.json_ld_objects.append(json.loads(raw))
                    except json.JSONDecodeError as err:
                        self.checks.findings.append(f"COD-07: JSON-LD inválido ({err.msg})")
                self.in_json_ld = False
                self.json_ld_chunks = []
            elif self.in_inline_js:
                code = "".join(self.js_chunks).strip()
                if code:
                    self.inline_js_blocks.append(code)
                self.in_inline_js = False
                self.js_chunks = []
            self.in_script = False
        elif tag == "style":
            if self.in_style:
                css_err = css_delimiters("".join(self.style_chunks))
                if css_err:
                    self.checks.findings.append(f"COD-03: CSS desbalanceado en <style> (L{self.style_line}): {css_err}")
                self.in_style = False
                self.style_chunks = []
        self._pop_tag(tag, line)

    def handle_data(self, data):
        if self.in_json_ld:
            self.json_ld_chunks.append(data)
            return
        if self.in_inline_js:
            self.js_chunks.append(data)
            return
        if self.in_style:
            self.style_chunks.append(data)
            return
        if self.in_script:
            return
        if "[[" in data or DRAFT_TODO.search(data) or DRAFT_PENDING.search(data):
            self.checks.findings.append("CNT-01: posible nota interna o marcador provisional en texto visible")

    def handle_comment(self, data):
        if any(marker in data for marker in EMBARGO_MARKERS) and "--" in data:
            self.checks.findings.append("GOV-04: bloque de embargo con '--' interno en comentario HTML")

    def finalize(self):
        for identifier in sorted(self.checks.ids):
            if self.checks.ids[identifier] > 1 and identifier not in self.checks.svg_ids:
                self.checks.findings.append(f"COD-03: ID HTML duplicado: {identifier}")
        for target in sorted(set(self.anchor_targets)):
            if target not in self.checks.ids:
                self.checks.findings.append(f"COD-03: ancla interna sin destino: #{target}")
        for target in sorted(set(self.aria_targets)):
            if target not in self.checks.ids:
                self.checks.findings.append(f"COD-03: referencia ARIA sin destino: #{target}")
        for open_tag, open_line in self.tag_stack:
            self.checks.findings.append(f"COD-03: etiqueta <{open_tag}> sin cerrar (L{open_line})")
        if self.h1_count > 1:
            self.checks.findings.append(f"COD-03: múltiples etiquetas <h1> ({self.h1_count})")


def check_js_syntax(blocks, findings):
    if not blocks:
        return
    node = shutil.which("node")
    if not node:
        findings.append("COD-03: --check-js requiere 'node' disponible en PATH")
        return
    with tempfile.TemporaryDirectory() as tmp:
        for index, code in enumerate(blocks, start=1):
            script_path = Path(tmp) / f"inline_{index}.js"
            script_path.write_text(code, encoding="utf-8")
            proc = subprocess.run(
                [node, "--check", str(script_path)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if proc.returncode != 0:
                detail = (proc.stderr or proc.stdout).strip().splitlines()[:2]
                findings.append(f"COD-03: error de sintaxis JS (bloque #{index}): {' | '.join(detail)}")


def _extract_jsonld_lang(json_ld_objects):
    for obj in json_ld_objects:
        if isinstance(obj, dict) and obj.get("inLanguage"):
            return str(obj["inLanguage"]).strip().lower()
    return None


def inspect_html(path, *, check_js=False):
    checks = SvgChecks()
    text = path.read_text(encoding="utf-8-sig")
    check_jsdelivr(text, checks.findings)
    check_private_paths(text, checks.findings)
    parser = HtmlChecksParser(checks)
    parser.feed(text)
    parser.close()
    parser.finalize()
    if parser.svg_depth:
        checks.findings.append("SVG en HTML sin cierre")
    if check_js:
        check_js_syntax(parser.inline_js_blocks, checks.findings)
    meta = {
        "ids": set(checks.ids.keys()),
        "svg_count": parser.svg_count,
        "img_srcs": Counter(parser.img_srcs),
        "json_ld_count": len(parser.json_ld_objects),
        "root_lang": parser.root_lang,
        "json_ld_lang": _extract_jsonld_lang(parser.json_ld_objects),
    }
    return checks.results(), meta


def compare_pair(path_a, path_b, *, check_js=False):
    """Comprueba paridad estructural básica entre dos ediciones HTML (p. ej. ES/EN)."""
    findings_a, meta_a = inspect_html(path_a, check_js=check_js)
    findings_b, meta_b = inspect_html(path_b, check_js=check_js)
    pair_findings = []

    only_a = sorted(meta_a["ids"] - meta_b["ids"])
    only_b = sorted(meta_b["ids"] - meta_a["ids"])
    if only_a:
        pair_findings.append(f"TRA-01: IDs solo en {path_a.name} ({len(only_a)}): {', '.join(only_a[:8])}")
    if only_b:
        pair_findings.append(f"TRA-01: IDs solo en {path_b.name} ({len(only_b)}): {', '.join(only_b[:8])}")

    if meta_a["svg_count"] != meta_b["svg_count"]:
        pair_findings.append(
            f"TRA-01: distinto número de SVG ({path_a.name}={meta_a['svg_count']} vs {path_b.name}={meta_b['svg_count']})"
        )
    if meta_a["img_srcs"] != meta_b["img_srcs"]:
        pair_findings.append("TRA-01: las fuentes src de <img> no coinciden entre pares")
    if meta_a["json_ld_count"] != meta_b["json_ld_count"]:
        pair_findings.append(
            f"TRA-01: distinto número de bloques JSON-LD ({meta_a['json_ld_count']} vs {meta_b['json_ld_count']})"
        )

    for label, meta in ((path_a.name, meta_a), (path_b.name, meta_b)):
        if meta["root_lang"] and meta["json_ld_lang"] and meta["root_lang"][:2] != meta["json_ld_lang"][:2]:
            pair_findings.append(
                f"TRA-01: idioma incoherente en {label} (HTML={meta['root_lang']!r} vs JSON-LD={meta['json_ld_lang']!r})"
            )
    if meta_a["root_lang"] and meta_b["root_lang"] and meta_a["root_lang"][:2] == meta_b["root_lang"][:2]:
        pair_findings.append(
            f"TRA-01: ambos archivos declaran el mismo idioma ({meta_a['root_lang']!r})"
        )

    return findings_a, findings_b, pair_findings


def validate(path, *, check_js=False):
    suffix = path.suffix.lower()
    if suffix in (".html", ".htm"):
        findings, _ = inspect_html(path, check_js=check_js)
        return findings
    checks = SvgChecks()
    if suffix in (".xml", ".svg"):
        data = path.read_bytes()
        text = data.decode("utf-8-sig", errors="replace")
        if suffix == ".xml" and not re.match(rb"<\?xml\s", data):
            checks.findings.append("REG-09: la declaración XML debe abrir la primera línea")
        if suffix == ".xml":
            check_jsdelivr(text, checks.findings)
        check_private_paths(text, checks.findings)
        root = ElementTree.fromstring(data)
        if suffix == ".svg" and root.tag not in ("svg", SVG_NS + "svg"):
            checks.findings.append("El elemento raíz del archivo SVG debe ser svg")
        inspect_xml(root, checks, is_xml=(suffix == ".xml"))
    else:
        raise ValueError("formato no admitido (usa .xml, .svg, .html o .htm)")
    return checks.results()


def inspect_xml(element, checks, in_svg=False, is_xml=False):
    tag = element.tag.rsplit("}", 1)[-1]
    in_svg = in_svg or tag == "svg"
    checks.inspect(tag, element.attrib, in_svg)
    if is_xml and tag == "script" and element.text:
        cleaned = URL_SCHEME.sub("", element.text)
        if XML_LINE_COMMENT.search(cleaned):
            checks.findings.append("GOV-04/REG-09: comentario '//' dentro de <script> en tema XML")
    for child in element:
        inspect_xml(child, checks, in_svg, is_xml)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="Archivos XML, SVG o HTML")
    parser.add_argument("--check-js", action="store_true", help="Comprueba sintaxis de <script> embebidos con node --check")
    parser.add_argument("--pair", type=Path, help="Archivo HTML hermano (p. ej. edición EN) para comprobar paridad estructural")
    args = parser.parse_args(argv)
    failed = False

    if args.pair:
        if len(args.files) != 1:
            print("--pair requiere exactamente un archivo principal como argumento posicional", file=sys.stderr)
            return 2
        try:
            fa, fb, fp = compare_pair(args.files[0], args.pair, check_js=args.check_js)
        except (OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            return 1
        for path, findings in ((args.files[0], fa), (args.pair, fb)):
            if findings:
                failed = True
                for finding in findings:
                    print(f"{path}: {finding}", file=sys.stderr)
            else:
                print(f"{path}: comprobaciones estáticas correctas")
        if fp:
            failed = True
            for finding in fp:
                print(f"PARIDAD ({args.files[0].name} <-> {args.pair.name}): {finding}", file=sys.stderr)
        else:
            print(f"PARIDAD ({args.files[0].name} <-> {args.pair.name}): paridad estructural correcta")
        return int(failed)

    for path in args.files:
        try:
            findings = validate(path, check_js=args.check_js)
        except (OSError, ValueError, ElementTree.ParseError) as error:
            findings = [str(error)]
        if findings:
            failed = True
            for finding in findings:
                print(f"{path}: {finding}", file=sys.stderr)
        else:
            print(f"{path}: comprobaciones estáticas correctas")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
