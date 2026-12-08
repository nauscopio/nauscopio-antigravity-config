"""Comprobaciones estáticas de archivos locales de Nauscopio, sin red."""

import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote
from xml.etree import ElementTree


SVG_NS = "{http://www.w3.org/2000/svg}"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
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


def check_jsdelivr(text, findings):
    for match in JSDELIVR_UNPINNED.finditer(text):
        findings.append(f"GOV-04: URL jsDelivr sin SHA completo ({match.group(0).strip()})")
    for match in JSDELIVR_NAUSCOPIO.finditer(text):
        ref = match.group(1)
        if ref.lower() not in ("main", "latest") and not FULL_SHA.match(ref):
            findings.append(f"GOV-04: URL jsDelivr de nauscopio-assets sin SHA de 40 caracteres ({match.group(0).strip()})")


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
        self.in_script = False
        self.in_style = False
        self.in_json_ld = False
        self.json_ld_chunks = []
        self.anchor_targets = []

    def handle_starttag(self, tag, attrs):
        attr_map = {key.lower(): (value or "") for key, value in attrs}
        if tag == "svg":
            self.svg_depth += 1
        elif tag == "script":
            self.in_script = True
            if attr_map.get("type", "").strip().lower() == "application/ld+json":
                self.in_json_ld = True
                self.json_ld_chunks = []
        elif tag == "style":
            self.in_style = True

        self.checks.inspect(tag, attr_map, self.svg_depth > 0)

        if tag == "img":
            src = attr_map.get("src", "").strip()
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

    def handle_endtag(self, tag):
        if tag == "svg" and self.svg_depth:
            self.svg_depth -= 1
        elif tag == "script":
            if self.in_json_ld:
                raw = "".join(self.json_ld_chunks).strip()
                if raw:
                    try:
                        json.loads(raw)
                    except json.JSONDecodeError as err:
                        self.checks.findings.append(f"COD-07: JSON-LD inválido ({err.msg})")
                self.in_json_ld = False
                self.json_ld_chunks = []
            self.in_script = False
        elif tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_json_ld:
            self.json_ld_chunks.append(data)
            return
        if self.in_script or self.in_style:
            return
        if "[[" in data or DRAFT_TODO.search(data) or DRAFT_PENDING.search(data):
            self.checks.findings.append("CNT-01: posible nota interna o marcador provisional en texto visible")

    def handle_comment(self, data):
        if any(marker in data for marker in EMBARGO_MARKERS) and "--" in data:
            self.checks.findings.append("GOV-04: bloque de embargo con '--' interno en comentario HTML")

    def finalize(self):
        for target in sorted(set(self.anchor_targets)):
            if target not in self.checks.ids:
                self.checks.findings.append(f"COD-03: ancla interna sin destino: #{target}")


def validate(path):
    checks = SvgChecks()
    suffix = path.suffix.lower()
    if suffix in (".html", ".htm"):
        text = path.read_text(encoding="utf-8-sig")
        check_jsdelivr(text, checks.findings)
        parser = HtmlChecksParser(checks)
        parser.feed(text)
        parser.close()
        parser.finalize()
        if parser.svg_depth:
            checks.findings.append("SVG en HTML sin cierre")
    elif suffix in (".xml", ".svg"):
        data = path.read_bytes()
        text = data.decode("utf-8-sig", errors="replace")
        if suffix == ".xml" and not re.match(rb"<\?xml\s", data):
            checks.findings.append("REG-09: la declaración XML debe abrir la primera línea")
        if suffix == ".xml":
            check_jsdelivr(text, checks.findings)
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
    args = parser.parse_args(argv)
    failed = False
    for path in args.files:
        try:
            findings = validate(path)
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
