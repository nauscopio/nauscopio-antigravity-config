"""Comprobaciones estáticas de archivos locales de Nauscopio, sin red."""

import argparse
import hashlib
from collections import Counter
from html.parser import HTMLParser
from html import unescape
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import parse_qsl, unquote, urlsplit
from xml.etree import ElementTree


SVG_NS = "{http://www.w3.org/2000/svg}"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img",
    "input", "link", "meta", "param", "source", "track", "wbr",
})
ARTICLE_TYPES = frozenset({"TechArticle", "Article", "BlogPosting", "CollectionPage", "WebPage"})
JS_MIME = re.compile(
    r"^(?:(?:text|application)/(?:x-)?(?:javascript|ecmascript)|text/(?:javascript1\.[0-5]|jscript|livescript))$",
    re.IGNORECASE,
)
FRAGMENT_URL = re.compile(r"""url\(\s*['"]?#([^\s'")]+)['"]?\s*\)""")
JSDELIVR_UNPINNED = re.compile(r"cdn\.jsdelivr\.net/[^\s\"'<>]*@(?:main|latest)(?:[/?#\"'\s<>]|$)", re.IGNORECASE)
JSDELIVR_NAUSCOPIO = re.compile(r"cdn\.jsdelivr\.net/gh/nauscopio/nauscopio-assets(?:@([^/?#\"'\s<>]*)|([/?#\"'\s<>]|$))", re.IGNORECASE)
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


def _reject_json_constant(_value):
    raise ValueError("Constante JSON no admitida (NaN/Infinity)")


def sanitize_findings(findings):
    """Evita volcar rutas locales privadas en los mensajes de diagnóstico."""
    cleaned = []
    for item in findings:
        if item.startswith("GOV-10: posible ruta local privada"):
            cleaned.append("GOV-10: posible ruta local privada (valor omitido)")
        elif private_path_present(item):
            code = item.partition(":")[0]
            prefix = code if re.fullmatch(r"[A-Z]+-\d+", code) else "GOV-10"
            cleaned.append(f"{prefix}: dato con ruta privada omitido")
        else:
            cleaned.append(item)
    return cleaned


CSS_URL_FUNC = re.compile(r"""url\(\s*(?:"([^"]+)"|'([^']+)'|([^)\s'"]+))\s*\)""", re.IGNORECASE)
QUOTED_LITERAL = re.compile(r'"([^"]+)"|\'([^\']+)\'')


def check_jsdelivr_url(url, findings, *, label=None):
    parsed = urlsplit(url.strip())
    if (parsed.hostname or "").lower() != "cdn.jsdelivr.net":
        return
    path = parsed.path
    suffix = f" ({label})" if label else ""
    if re.search(r"@(?:main|latest)(?:/|$)", path, re.IGNORECASE):
        findings.append(f"GOV-04: URL jsDelivr sin SHA completo{suffix}")
    m = re.match(r"^/gh/nauscopio/nauscopio-assets(?:@([^/]*)|(?=/|$))", path, re.IGNORECASE)
    if m:
        ref = m.group(1)
        if ref is None or ref == "":
            findings.append(f"GOV-04: URL jsDelivr de nauscopio-assets sin SHA de 40 caracteres (falta @sha){suffix}")
        elif ref.lower() not in ("main", "latest") and not FULL_SHA.match(ref):
            findings.append(f"GOV-04: URL jsDelivr de nauscopio-assets sin SHA de 40 caracteres{suffix}")


COMPOUND_ASSET_URLS_V2 = True
STRICT_BASE_V1 = True


def _extract_attr_urls(attr_name, attr_val):
    ns, _, local = attr_name.rpartition("}")
    local_low = local.lower()
    if local_low == "style":
        return [m.group(1) or m.group(2) or m.group(3) for m in CSS_URL_FUNC.finditer(attr_val)]
    if local_low in ("srcset", "imagesrcset"):
        # A URL can contain commas (data URI, query). A comma at the end of
        # its token or after a descriptor terminates a candidate.
        urls = []
        position = 0
        while position < len(attr_val):
            match = re.compile(r"[^\s,]\S*").search(attr_val, position)
            if not match:
                break
            url = match.group()
            urls.append(url.rstrip(","))
            position = match.end()
            if not url.endswith(","):
                comma = attr_val.find(",", position)
                if comma < 0:
                    break
                position = comma + 1
        return urls
    if local_low.startswith("expr:") or "expr" in ns.lower():
        urls = []
        for m in QUOTED_LITERAL.finditer(attr_val):
            lit = (m.group(1) or m.group(2) or "").strip()
            if lit:
                urls.append(lit)
        return urls or [attr_val.strip()]
    return [attr_val.strip()]


def _check_attr_jsdelivr(tag, attr_name, attr_val, findings, *, line=None):
    urls = _extract_attr_urls(attr_name, attr_val)
    local_name = attr_name.rsplit("}", 1)[-1]
    loc = f" L{line}" if line is not None else ""
    for idx, url in enumerate(urls, 1):
        if "cdn.jsdelivr.net" in url.lower():
            pos = f"#{idx}" if len(urls) > 1 else ""
            check_jsdelivr_url(url, findings, label=f"<{tag} {local_name}{pos}>{loc}")


def check_jsdelivr(text, findings):
    # Sin esta subcadena obligatoria, cada URL puede volver a recorrer el resto del CSS.
    if re.search(r"@(?:main|latest)", text, re.IGNORECASE):
        for match in JSDELIVR_UNPINNED.finditer(text):
            findings.append(f"GOV-04: URL jsDelivr sin SHA completo ({match.group(0).strip()})")
    for match in JSDELIVR_NAUSCOPIO.finditer(text):
        ref = match.group(1)
        if ref is None or ref == "":
            findings.append("GOV-04: URL jsDelivr de nauscopio-assets sin SHA de 40 caracteres (falta @sha)")
        elif ref.lower() not in ("main", "latest") and not FULL_SHA.match(ref):
            findings.append(f"GOV-04: URL jsDelivr de nauscopio-assets sin SHA de 40 caracteres ({match.group(0).strip()})")


# Match absolute drive paths beyond Users, excluding documented placeholders.
ABSOLUTE_WINDOWS_PATH = re.compile(
    r"(?<![A-Za-z0-9_])(?:[A-Za-z]:[\\/]+)(?!<|&lt;|RUTA(?:[\\/]|$)|ruta(?:[\\/]|$))"
    r"""[^ \t\r\n"'<>]+""", re.IGNORECASE
)


# UNC paths and file URLs are local references, not ordinary HTTPS URLs.
NETWORK_LOCAL_PATH = re.compile(
    r"""(?<![A-Za-z0-9_\\])\\{2,}[^\\/\s"'<>\x60]+[\\/]+[^\\/\s"'<>\x60]+"""
    r"""|(?<![A-Za-z0-9_])file://[^\s"'<>\x60]+""", re.IGNORECASE
)


def private_path_present(text):
    decoded = unescape(text)
    # The original Users pattern has explicit placeholder exemptions. Preserve them.
    # Las entidades solo requieren otra inspección si cambian el texto.
    values = (text,) if decoded == text else (text, decoded)
    for value in values:
        # Las tres expresiones requieren alguna barra. Evita recorrer listas largas de puntos.
        if len(value) >= 4096 and "/" not in value and "\\" not in value:
            continue
        if PRIVATE_PATH.search(value) or NETWORK_LOCAL_PATH.search(value):
            return True
        for match in ABSOLUTE_WINDOWS_PATH.finditer(value):
            candidate = match.group()
            tail = re.sub(r"^[A-Za-z]:[\\/]+", "", candidate)
            if re.match(r"Users[\\/]+", tail, re.I):
                # Respect the intentional Users placeholder exemptions above.
                continue
            if re.match(r"(?:ruta|path|example|ejemplo|placeholder)(?:[\\/]|$)", tail, re.I):
                continue
            return True
    return False


def check_private_paths(text, findings):
    if private_path_present(text):
        marker = "GOV-10: posible ruta local privada (valor omitido)"
        if marker not in findings:
            findings.append(marker)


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


def _collect_article_meta(obj, languages, versions, findings=None):
    if isinstance(obj, list):
        for item in obj:
            _collect_article_meta(item, languages, versions, findings)
        return
    if not isinstance(obj, dict):
        return
    if "@graph" in obj:
        _collect_article_meta(obj["@graph"], languages, versions, findings)
    if "@type" not in obj:
        return
    types = obj.get("@type", [])
    if not isinstance(types, list):
        types = [types]
    if any(not isinstance(t, str) for t in types):
        if findings is not None:
            findings.append("COD-07: @type de JSON-LD contiene un tipo no válido")
        return
    if any(t in ARTICLE_TYPES for t in types):
        in_lang = obj.get("inLanguage")
        if isinstance(in_lang, str) and in_lang.strip():
            languages.add(in_lang.strip().lower().split("-")[0])
        ver = obj.get("version")
        if ver is not None and str(ver).strip():
            versions.add(str(ver).strip())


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
            if name in ("aria-labelledby", "aria-describedby", "aria-controls"):
                self.references.update(value.split())
            self.references.update(FRAGMENT_URL.findall(value))

    def results(self):
        for identifier in sorted(self.svg_ids):
            if self.ids[identifier] > 1:
                self.findings.append(f"REG-22: ID SVG duplicado: {identifier}")
        for identifier in sorted(self.references - self.ids.keys()):
            self.findings.append(f"REG-22: referencia SVG sin destino: #{identifier}")
        return sanitize_findings(self.findings)


class HtmlChecksParser(HTMLParser):
    def __init__(self, checks):
        super().__init__()
        self.checks = checks
        self.svg_depth = 0
        self.svg_count = 0
        self.style_count = 0
        self.external_scripts = 0
        self.blogger_notes = []
        self.in_script = False
        self.in_style = False
        self.in_json_ld = False
        self.in_inline_js = False
        self.js_is_module = False
        self.script_line = 0
        self.json_ld_chunks = []
        self.js_chunks = []
        self.inline_js_blocks = []
        self._checked_js = 0
        self.style_chunks = []
        self.style_line = 0
        self.anchor_targets = []
        self.aria_targets = []
        self.tag_stack = []
        self.img_srcs = []
        self.json_ld_objects = []
        self.json_ld_incomplete = False
        self.html_languages = set()
        self.json_ld_languages = set()
        self.versions = set()
        self.root_lang = None
        self.h1_count = 0

    def close(self):
        super().close()
        check_blogger_blocks(self.inline_js_blocks[self._checked_js:], self.checks.findings, self.blogger_notes)
        self._checked_js = len(self.inline_js_blocks)

    def _add_html_lang(self, value):
        if isinstance(value, str) and value.strip():
            norm = value.strip().lower()
            self.html_languages.add(norm.split("-")[0])
            self.root_lang = norm

    def handle_starttag(self, tag, attrs):
        attr_map = {key.lower(): (value or "") for key, value in attrs}
        line = self.getpos()[0]
        if len(attr_map) != len(attrs):
            self.checks.findings.append(f"COD-03: atributos HTML duplicados en <{tag}> (L{line})")

        if tag == "html" and attr_map.get("lang"):
            self._add_html_lang(attr_map["lang"])
        if attr_map.get("id") == "p52-report" and attr_map.get("lang"):
            self._add_html_lang(attr_map["lang"])
        if tag == "h1":
            self.h1_count += 1

        if tag == "svg":
            self.svg_depth += 1
            self.svg_count += 1
        elif tag == "script":
            self.in_script = True
            self.script_line = line
            if "src" in attr_map:
                if not attr_map["src"].strip():
                    self.checks.findings.append(f"COD-03: src de <script> vacío (L{line})")
                else:
                    self.external_scripts += 1
            else:
                script_type = attr_map.get("type", "").partition(";")[0].strip().lower()
                if script_type == "application/ld+json":
                    self.in_json_ld = True
                    self.json_ld_chunks = []
                elif script_type in ("", "module") or JS_MIME.match(script_type):
                    self.in_inline_js = True
                    self.js_is_module = (script_type == "module")
                    self.js_chunks = []
        elif tag == "style":
            self.in_style = True
            self.style_count += 1
            self.style_chunks = []
            self.style_line = line

        self.checks.inspect(tag, attr_map, self.svg_depth > 0)

        if self.svg_depth == 0:
            for attr in ("aria-labelledby", "aria-describedby", "aria-controls"):
                if attr_map.get(attr):
                    self.aria_targets.extend(attr_map[attr].split())

        for attr_name, attr_val in attr_map.items():
            if "cdn.jsdelivr.net" in attr_val.lower():
                _check_attr_jsdelivr(tag, attr_name, attr_val, self.checks.findings, line=line)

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
                bad_params = sorted({
                    k for k, _ in parse_qsl(urlsplit(href).query, keep_blank_values=True)
                    if k.lower() == "tag" or k.lower().startswith("utm_")
                })
                label = ", ".join(bad_params) if bad_params else "utm/tag"
                self.checks.findings.append(f"CNT-01: enlace con parámetro promocional o referido ({label})")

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
                if not raw:
                    self.checks.findings.append(f"COD-07: JSON-LD vacío (L{self.script_line})")
                else:
                    try:
                        obj = json.loads(raw, parse_constant=_reject_json_constant)
                        check_blogger_json(raw, obj, self.script_line, self.checks.findings)
                        if not isinstance(obj, (dict, list)):
                            self.checks.findings.append(f"COD-07: raíz JSON-LD no es un objeto ni lista de objetos (L{self.script_line})")
                        else:
                            self.json_ld_objects.append(obj)
                            _collect_article_meta(obj, self.json_ld_languages, self.versions, self.checks.findings)
                            if isinstance(obj, list) and any(not isinstance(node, dict) for node in obj):
                                self.checks.findings.append(f"COD-07: raíz JSON-LD contiene elementos no objeto (L{self.script_line})")
                    except RecursionError:
                        self.json_ld_incomplete = True
                        self.checks.findings.append(
                            f"SIN ACCESO: JSON-LD supera el límite de anidación de Python (L{self.script_line})"
                        )
                    except ValueError as err:
                        self.checks.findings.append(f"COD-07: JSON-LD inválido ({err})")
                self.in_json_ld = False
                self.json_ld_chunks = []
            elif self.in_inline_js:
                code = "".join(self.js_chunks)
                self.inline_js_blocks.append((self.js_is_module, self.script_line, code))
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
        if "cdn.jsdelivr.net" in data.lower():
            check_jsdelivr(data, self.checks.findings)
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
        all_langs = self.html_languages | self.json_ld_languages
        if len(all_langs) > 1:
            self.checks.findings.append(
                f"COD-07: idioma incoherente entre HTML y JSON-LD ({', '.join(sorted(all_langs))})"
            )


# REG-36. Never evaluate scripts supplied by a page.
ENTITY = re.compile(r"&#(?:0*(?:8364|8217)|x0*(?:20ac|2019));", re.I)
ESCAPED_TEXT = re.compile(r"\\u(?:(?:20ac|2019)|\{0*(?:20ac|2019)\})", re.I)


def exposed(text):
    return "€" in text or "’" in text or bool(ENTITY.search(text))


def check_blogger_json(raw, obj, line, findings):
    stack = [obj]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, str) and (ENTITY.search(item) or ESCAPED_TEXT.search(item)):
            findings.append(f"REG-36: entidad o escape literal en JSON-LD interpretado (L{line})")
            return
    if exposed(raw):
        findings.append(f"REG-36: símbolo sin proteger en JSON-LD (L{line})")


REG36_SCRIPT = Path(__file__).resolve().with_name("reg36.mjs")
ACORN_JS = REG36_SCRIPT.parent / "vendor/acorn-8.19.2/acorn.mjs"
ACORN_SHA256 = "7ae995d30aa3613cc5a97642bd65b6fe9416aca8c1f4d2f66bd73b1376360040"
REG36_DIAGNOSTICS = {
    "raw": "REG-36: símbolo o entidad en cadena JS",
    "decoded": "REG-36: entidad o escape literal en cadena JS interpretada",
    "review": "AVISO REG-36: revisar comentario, expresión regular o plantilla etiquetada",
    "syntax": "SIN ACCESO: REG-36 no pudo analizar la sintaxis JS",
    "incomplete": "SIN ACCESO: análisis JS de REG-36 incompleto",
}


def check_blogger_blocks(blocks, findings, notes):
    """Parse relevant inline scripts in one local Node process per document."""
    pending = [(module, line, code) for module, line, code in blocks if exposed(code) or "\\" in code]
    if not pending:
        return
    node = shutil.which("node")
    if not node:
        findings.append("SIN ACCESO: REG-36 requiere Node en PATH para analizar estas cadenas JS")
        return
    payload = {
        "blocks": [(module, code) for module, _, code in pending],
        "entity": ENTITY.pattern,
        "escaped": ESCAPED_TEXT.pattern,
    }
    try:
        if hashlib.sha256(ACORN_JS.read_bytes()).hexdigest() != ACORN_SHA256:
            findings.append("SIN ACCESO: huella incorrecta de Acorn para REG-36")
            return
        proc = subprocess.run(
            [node, str(REG36_SCRIPT)], input=json.dumps(payload).encode("ascii"),
            capture_output=True, timeout=15, check=True,
        )
        results = json.loads(proc.stdout)
        if (not isinstance(results, list) or len(results) != len(pending)
                or any(not isinstance(s, str) or (s != "ok" and s not in REG36_DIAGNOSTICS)
                       for s in results)):
            raise ValueError("invalid REG-36 response")
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError) as err:
        findings.append(f"SIN ACCESO: analizador JS de REG-36 ({type(err).__name__})")
        return
    for (_, line, _), status in zip(pending, results):
        if status != "ok":
            target = notes if status == "review" else findings
            target.append(f"{REG36_DIAGNOSTICS[status]} (L{line})")


def check_blogger_js(code, line, findings, notes, *, is_module=False):
    """Single-block entry point for callers that do not parse a full HTML page."""
    check_blogger_blocks([(is_module, line, code)], findings, notes)


# Un Script independiente por bloque, sin envoltorio CommonJS ni ejecución.
_CHECK_CLASSICS = """
const fs = require('fs'), vm = require('vm');
let result = '';
for (const source of JSON.parse(fs.readFileSync(0, 'utf8'))) {
    try {
        new vm.Script(source);
        result += '0';
    } catch (error) {
        result += error instanceof SyntaxError ? '1' : 'E';
    }
}
process.stdout.write(result);
"""


def _js_batches(blocks):
    """En Windows la escritura a stdin es síncrona y puede retrasar el timeout."""
    windows = sys.platform == "win32"
    limit = 2048 if windows else 262144
    batch = []
    size = 0
    for is_module, line, code in blocks:
        block = (is_module, line, code)
        # Los sustitutos aislados se rechazan al codificar el bloque individual.
        weight = len(code)
        single = is_module or weight > limit or not code.strip() or re.search(r"[\ud800-\udfff]", code)
        if windows and not single:
            # Dos bytes por elemento: [] para el primero y ", " para cada siguiente.
            weight = len(json.dumps(code, ensure_ascii=False).encode("utf-8")) + 2
            single = weight > limit
        if batch and (single or len(batch) == 64 or size + weight > limit):
            yield batch
            batch = []
            size = 0
        if single:
            yield [block]
        else:
            batch.append(block)
            size += weight
    if batch:
        yield batch


def _check_classics(node, batch, findings):
    from time import monotonic

    payload = json.dumps([code for _, _, code in batch], ensure_ascii=False).encode("utf-8")
    first = batch[0][1]
    failure = None
    try:
        proc = subprocess.run([node, "-e", _CHECK_CLASSICS], input=payload,
                              capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as err:
        failure = f"SIN ACCESO: Node.js en L{first} ({type(err).__name__})"
    else:
        if proc.returncode != 0:
            failure = f"SIN ACCESO: Node.js terminó con código {proc.returncode} en L{first}"
        elif len(proc.stdout) != len(batch) or proc.stdout.strip(b"01E"):
            failure = f"SIN ACCESO: respuesta inválida de Node.js en L{first}"

    # Una respuesta incompleta no acredita ningún bloque. Conservar el fallo
    # aunque el reintento funcione y compartir 15 s entre todas las recuperaciones.
    if failure:
        findings.append(failure)
    statuses = b"E" * len(batch) if failure else proc.stdout
    deadline = monotonic() + 15
    for index, (block, status) in enumerate(zip(batch, statuses)):
        _, line, _ = block
        if status == ord("E"):
            errors = []
            remaining = deadline - monotonic()
            if remaining > 0:
                _check_single_js(node, block, errors, timeout=remaining)
            else:
                errors.append(f"SIN ACCESO: Node.js en L{line} (TimeoutExpired)")
            if not errors and not failure:
                findings.append(f"SIN ACCESO: fallo de compilación de Node.js en L{line}")
            elif index or errors != [failure]:
                findings.extend(errors)
        elif status == ord("1"):
            findings.append(f"COD-03: error de sintaxis JS (script, bloque en L{line})")


def check_js_syntax(blocks, findings):
    """Comprueba sintaxis JS vía stdin sin ejecutar el código del candidato."""
    if not blocks:
        return
    node = shutil.which("node")
    if not node:
        findings.append("SIN ACCESO: --check-js requiere 'node' disponible en PATH")
        return
    if not isinstance(blocks, (list, tuple)) or len(blocks) == 1:
        for block in blocks:
            _check_single_js(node, block, findings)
        return
    for batch in _js_batches(blocks):
        if len(batch) > 1:
            _check_classics(node, batch, findings)
        else:
            _check_single_js(node, batch[0], findings)


def _check_single_js(node, block, findings, *, timeout=None):
    is_module, line, code = block
    if not code.strip():
        findings.append(f"COD-03: bloque JS vacío (L{line})")
        return
    mode = "module" if is_module else "script"
    cmd = (
        [node, "--check", "--input-type=module", "-"]
        if is_module
        else [node, "-e", 'const fs=require("fs"),vm=require("vm");new vm.Script(fs.readFileSync(0,"utf8"));']
    )
    try:
        proc = subprocess.run(
            cmd,
            input=code.encode("utf-8"),
            capture_output=True,
            timeout=15 if timeout is None else timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        findings.append(f"SIN ACCESO: Node.js en L{line} ({type(err).__name__})")
        return
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace")
        if "SyntaxError" in stderr and (timeout is None or proc.returncode == 1):
            findings.append(f"COD-03: error de sintaxis JS ({mode}, bloque en L{line})")
        else:
            findings.append(f"SIN ACCESO: Node.js terminó con código {proc.returncode} en L{line}")
    elif timeout is not None and proc.stdout:
        findings.append(f"SIN ACCESO: respuesta inválida de Node.js en L{line}")


# Integridad documental opcional. Se trabaja sobre el texto ya leído por inspect_html.
_VERSION = re.compile(r"(?i)\b(?:v(?=\d)|(?<!\d\s)v(?:ersion|ersión|ersió)?\.?\s*)(\d+(?:\.\d+)*(?:-[a-z]{2})?)\b")
_SUPER_DIGITS = "⁰¹²³⁴⁵⁶⁷⁸⁹"
_SUPER_INT = re.compile(r"[⁺⁻]?[" + _SUPER_DIGITS + r"]+")
_FROM_SUPER = str.maketrans(_SUPER_DIGITS + "⁺⁻", "0123456789+-")


def _powers(text):
    # Delimitar el exponente para que 10³4 no se lea como 10³⁴.
    return _SUPER_INT.sub(lambda m: "^{" + m[0].translate(_FROM_SUPER) + "}", text)


_QUANTITY = re.compile(
    r"(?<![\w.])(?:(?P<currency_first>[€$£])\s*(?P<after>[+−-])[ \u00a0\u202f]*|"
    r"(?P<sign>[+−-]?)(?:(?P<currency>[€$£])\s*)?)"
    r"(?P<number>\d+(?:[.,]\d+|[ \u00a0\u202f]\d{3}(?!\d))*)"
    r"(?P<exponent>[eE][+−-]?\d+|\^\{[+−-]?\d+\})?"
    r"(?:\s*(?P<unit>°[CF]|[%‰€$£Ω°]|(?:[kMGTmunµμ]?m/(?:h|s)|"
    r"[kMGTmunµμ]?(?:Hz|Wh|W|V|A|F|H|s|m|g|J|Ω|B|Pa)|"
    r"dB(?:A|FS|V|m)?|ppm|EUR|USD|GBP|p\.p\.)(?!\w|['’]\w))"
    r"(?P<unit_power>\^\{[+−-]?\d+\})?)?"
)
_GEOMETRY = set("viewbox d points x y x1 y1 x2 y2 cx cy r rx ry width height transform "
                "pathlength preserveaspectratio data-value data-series data-scale".split())
_MARKERS = {"formula", "equation", "ecuacion", "ecuación", "math", "katex", "fórmula"}


_SCALE = re.compile(
    r"(?i)\s+(?:millions?|mill[oó]n(?:es)?|milions?)\b"
    r"(?:\s+(?:de\s+)?(?P<coin>euros?\b|EUR\b|USD\b|GBP\b|[€$£]))?"
)
_EURO = re.compile(r"(?i)\s+euros?\b")
_DECADES = {
    "es": ("años", "veinte treinta cuarenta cincuenta sesenta setenta ochenta noventa"),
    "ca": ("anys", "vint trenta quaranta cinquanta seixanta setanta vuitanta noranta"),
    "en": ("the", "twenties thirties forties fifties sixties seventies eighties nineties"),
}
_DECADE_WORDS = {
    lang: (re.compile(r"(?i)\b" + prefix + r"\s+(" + "|".join(words.split()) + r")\b"),
           dict(zip(words.split(), range(20, 100, 10))))
    for lang, (prefix, words) in _DECADES.items()
}
_HEADING_NUMBER = re.compile(r"^\f*(\d+(?:\.\d+)+)\f*\.\s+(?=[¿¡«“]*[^\W\d_])")
_HIDDEN_STYLE = re.compile(
    r"(?i)(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse))"
    r"\s*(?:!\s*important\s*)?(?:;|$)"
)


def _quantities(text, lang):
    """Normaliza decimales y agrupaciones válidas sin redondear a coma flotante."""
    decimal, group = (".", ",") if lang == "en" else (",", ".")
    text = _powers(text)
    # Una llamada numérica ocupa su lugar entre las medidas aunque la unidad
    # o la escala estén al otro lado de la llamada, dentro del mismo importe.
    previous = 0
    for match in _QUANTITY.finditer(text):
        for _ in range(text.count("\f", previous, match.start())):
            yield "", "nota"
        previous = match.start()
        raw = "".join(match["number"].split())
        whole, sep, fraction = raw.partition(decimal)
        if re.fullmatch(r"\d{1,3}(?:" + re.escape(group) + r"\d{3})+", whole):
            whole = whole.replace(group, "")
        if whole.isdigit() and (not sep or fraction.isdigit()):
            raw = (whole.lstrip("0") or "0") + ("." + fraction.rstrip("0")).rstrip(".")
        unit = match["currency_first"] or match["currency"] or match["unit"] or ""
        unit = {"EUR": "€", "USD": "$", "GBP": "£"}.get(unit, unit).replace("μ", "µ")
        unit += (match["unit_power"] or "").replace("−", "-")
        # Una década en inglés no representa tiempo en segundos.
        if (lang == "en" and unit == "s" and match.start("unit") == match.end("number")
                and re.fullmatch(r"[12]\d{2}0", match["number"])
                and re.search(r"(?i)\b(?:the|in|early|late|mid|during|that)[ -]+$", text[:match.start()])):
            unit = "decade"
        scale = _SCALE.match(text, match.end())
        if scale:
            if scale["coin"] and not unit:
                coin = scale["coin"].upper()
                unit = {"EURO": "€", "EUROS": "€", "EUR": "€", "USD": "$", "GBP": "£"}.get(coin, coin)
            unit += "×10^6"
        elif not unit and _EURO.match(text, match.end()):
            unit = "€"
        exponent = (match["exponent"] or "").lower().replace("−", "-")
        sign = match["after"] or match["sign"]
        yield sign.replace("−", "-") + raw + exponent, unit
    for _ in range(text.count("\f", previous)):
        yield "", "nota"


def _formula_amounts(parts):
    """Separar cantidades junto a una frontera de fórmula en línea."""
    if None not in parts:
        return "".join(parts)
    text = "".join(part for part in parts if part is not None)
    # No cortar una unidad, una potencia ni la continuación de un decimal.
    boundary = re.compile(r"(?<!\d[eE])(?:(?<=\w)(?=[+−-]\d)|(?<=[^\W\d])(?=\d))")
    result = []
    pos = 0
    for part in parts:
        if part is None:
            if boundary.match(text, pos):
                result.append("\v")
        else:
            result.append(part)
            pos += len(part)
    return "".join(result)


def _number_tokens(text, lang, tag):
    # Un epígrafe 3.10. no es el decimal inglés 3.1.
    if tag in ("li", "h1", "h2", "h3", "h4", "h5", "h6"):
        label = _HEADING_NUMBER.match(text)
        if label:
            # La etiqueta incluye separadores que pueden contener llamadas.
            before = (("", "nota"),) * label.start(1)
            after = (("", "nota"),) * text.count("\f", label.end(1), label.end())
            return (*before, (label[1], "epígrafe"), *after, *_quantities(text[label.end():], lang))
    return tuple(_quantities(text, lang))


def _numbers(text, lang, tag, notes=()):
    values = _number_tokens(text, lang, tag)
    if notes:
        # Vincular cada llamada en orden de lectura antes de mover el importe.
        calls = iter(notes)
        values = tuple((next(calls), u) if u == "nota" else (n, u) for n, u in values)
    if tag == "p" and lang in _DECADE_WORDS and _DECADE_WORDS[lang][0].search(text):
        pattern, decades = _DECADE_WORDS[lang]
        # Solo inferir el siglo cuando lo delimitan varias fechas del párrafo.
        years = {n for n, u in values if not u and re.fullmatch(r"[12]\d{3}", n)}
        centuries = {y[:2] for y in years}
        if len(years) > 1 and len(centuries) == 1:
            century = next(iter(centuries))
            values += tuple((century + str(decades[m[1].lower()]), "decade")
                            for m in pattern.finditer(text))
    if tag == "p" and any(u == "decade" for _, u in values):
        values = tuple(sorted(values, key=lambda x: x[1] == "decade"))
    # En prosa, la fecha puede preceder o seguir al importe. Mantener el
    # orden de las series, las tablas y las fórmulas, incluso con unidades.
    if tag == "p" and "=" not in text and "\n" not in text:
        years = [i for i, (n, u) in enumerate(values) if not u and re.fullmatch(r"[12]\d{3}", n)]
        money = [i for i, (_, u) in enumerate(values) if u.startswith(("€", "$", "£"))]
        if years and len(money) == 1 and money[0] > years[0]:
            i, j = years[0], money[0]
            if all(u == "nota" for _, u in values[i + 1:j]):
                end = j + 1
                while end < len(values) and values[end][1] == "nota":
                    end += 1
                values = values[:i] + values[j:end] + values[i:j] + values[end:]
    return values


def _formula(text, lang):
    compact = re.sub(r"\s+", "", _powers(text)).replace("−", "-")
    if lang != "en":
        compact = re.sub(r"(?<=\d),(?=\d)", ".", compact)
    return compact


def _split_explanation(text):
    """Una coma dentro de max(V, I) no da comienzo a la explicación."""
    depth = 0
    for i, char in enumerate(text):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth = max(0, depth - 1)
        elif not depth and char in ".,;" and text[i + 1:i + 2].isspace():
            return [text[:i], text[i + 1:]]
    return [text]


class _Note(str):
    """Una llamada conserva sus cifras y separa el texto sin cortar una unidad."""

    def __new__(cls, numbers):
        marker = super().__new__(cls, "\f")
        marker.numbers = numbers
        return marker


class _Document(HTMLParser):
    """Inventario por bloque, con líneas para localizar la primera diferencia de cada tipo."""

    def __init__(self, text, lang, strict):
        super().__init__()
        self.lang = lang
        self.strict = strict
        self.section = 0
        self.stack = []
        self.biblio_depths = set()
        self.visible_versions = {}
        self.hidden_depth = None
        self.filled_cells = set()
        self.math_depth = 0
        self.items = {}
        self.versions = {}
        self.leading_link = False
        # Con o sin <body>, registrar cada tramo suelto antes del bloque siguiente.
        self.loose_text = []
        self.equations = {}
        self.formula_numbers = {}
        self.loose_line = None
        self.feed(text)
        self.close()
        self._flush_loose_text()

    def _flush_loose_text(self, inline=None):
        if self.loose_line is None and inline is not None:
            self.loose_line = self.getpos()[0]
        if self.loose_line is not None:
            self._record_block("body", "text", self.loose_line, self.loose_text, inline=inline)
        self.loose_text.clear()
        if inline is None:
            self.loose_line = None

    def _open_badge(self):
        # Solo el texto propio de la insignia abre un tramo. Si envuelve una
        # llamada o fórmula, el elemento interior conserva su función.
        for i in range(len(self.stack) - 1, -1, -1):
            tag, role, line, parts = self.stack[i]
            if role == "badge" and not any(r in ("sup", "note") for _, r, _, _ in self.stack):
                role = self._flush_container(parts, "text") or "text"
                self.stack[i] = (tag, role, line, parts)
            if role:
                break

    def _flush_container(self, inline, child_role):
        # El texto directo antes de un bloque hijo precede a sus cifras.
        # Conservar completas las fórmulas. Las celdas se cuentan al cierre.
        for tag, role, line, chunks in reversed(self.stack):
            if role:
                if role in ("formula-inline", "badge-inline", "badge"):
                    continue
                if role == "formula" and child_role:
                    if inline is not None:
                        # Una insignia puede contener la unidad de la cifra anterior.
                        # Solo una fórmula anidada necesita además su propia firma.
                        self.formula_numbers[id(chunks)].append(None)
                        return "formula-inline" if child_role == "formula" else "badge-inline"
                    direct = self.formula_numbers[id(chunks)]
                    self._record_numbers(tag, line, direct, partial=True)
                    direct.clear()
                elif role == "text" and ((self.strict and inline is not None) or chunks or id(chunks) in self.equations):
                    self._record_block(tag, role, line, chunks, partial=True, inline=inline if self.strict else None)
                    chunks.clear()
                return
        self._flush_loose_text(inline if self.strict else None)

    def record(self, kind, value, line):
        if self.strict or kind == "cifras/unidades":
            self.items.setdefault(kind, []).append(((self.section, value), line))

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        line = self.getpos()[0]
        classes = set(a.get("class", "").lower().split())
        if (self.stack and self.stack[-1][1] == "omit") or tag in ("template", "script", "style"):
            if tag not in VOID_TAGS:
                self.stack.append((tag, "omit", line, []))
            return
        # Los paneles ocultos pueden abrirse. Solo se excluyen al acreditar versiones.
        if self.hidden_depth is None and tag not in VOID_TAGS and (
                "hidden" in a or _HIDDEN_STYLE.search(a.get("style", ""))):
            self.hidden_depth = len(self.stack) + 1
            for _, parts in self.visible_versions.values():
                parts.append(" ")
        if tag == "br":
            self.handle_data("\n")
        if tag in ("img", "svg", "math", "video", "audio", "canvas"):
            self._fill_cell()
        role = None
        if tag == "math" or classes & _MARKERS:
            role = "formula"
        elif tag == "title" and any(t == "svg" for t, *_ in self.stack):
            # El título accesible del gráfico forma parte de su contenido.
            role = "text"
        elif tag in ("p", "td", "th", "li", "dt", "dd", "figcaption", "text", "summary",
                     "h1", "h2", "h3", "h4", "h5", "h6", "div", "section", "article"):
            role = "text"
        if tag in ("header", "footer"):
            role = role or "text"
        children = []
        if role or tag in ("details", "aside"):
            inline = (role == "formula" or "badge" in classes) and tag not in (
                "article", "section", "div", "p", "li", "td", "th", "header", "footer")
            role = self._flush_container(children if inline else None, role) or role
        if role == "formula":
            self.formula_numbers[id(children)] = []
        if tag == "sup" and not role:
            reference = (a.get("role") in ("doc-noteref", "doc-biblioref")
                         or classes & {"footnote", "footnote-ref", "reference", "noteref"}
                         or self.leading_link)
            role = "note" if reference else "sup"
        elif tag == "a":
            # <a><sup>2</sup></a> puede ser una llamada. En <a>10 m<sup>2</sup></a>
            # el enlace ya contiene texto y el superíndice pertenece a la medida.
            self.leading_link = (a.get("href", "").startswith("#")
                                 or a.get("role") in ("doc-noteref", "doc-biblioref"))
            for i in range(len(self.stack) - 1, -1, -1):
                parent, kind, start, parts = self.stack[i]
                if kind == "sup" and (self.leading_link or a.get("href")):
                    self.stack[i] = (parent, "note", start, parts)
                if kind and kind != "badge":
                    break
        if tag in ("section", "details", "aside", "article"):
            self.section += 1
        if tag not in VOID_TAGS:
            # Aplazar la separación hasta encontrar contenido que no sea una nota.
            if not role and "badge" in classes:
                role = "badge"
            if role:
                for _, parts in self.visible_versions.values():
                    parts.append(" ")
            if tag in ("header", "footer") or "badge" in classes:
                # Una insignia dentro del pie nunca acredita también la cabecera.
                region = "footer" if tag == "footer" or any(
                    t == "footer" for t, *_ in self.stack) else "header"
                self.visible_versions[len(self.stack) + 1] = (region, [])
            if tag == "math":
                self.math_depth += 1
            if self.math_depth:
                self.record("fórmula MathML", tag, line)
            self.stack.append((tag, role, line, children))
        if tag in ("article", "section", "aside", "details", "summary", "p", "figure", "table", "svg",
                   "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "dl", "dt", "dd"):
            self.record("estructura", (tag, a.get("id")), line)
        if tag in ("table", "thead", "tbody", "tfoot", "tr", "td", "th", "caption", "col"):
            self.record("tabla", (tag, a.get("id"), a.get("rowspan", "1"),
                                  a.get("colspan", "1"), a.get("scope")), line)
        if tag == "svg" or (tag in ("path", "rect", "circle", "ellipse", "polygon", "polyline",
                                    "g", "line", "use", "text", "image") and
                            any(t == "svg" for t, *_ in self.stack)):
            self.record("geometría SVG", (tag, a.get("id"), tuple(sorted(
                (k, " ".join(v.split())) for k, v in a.items() if k in _GEOMETRY))), line)
        if tag == "cite" or a.get("role") in ("doc-biblioentry", "doc-biblioref"):
            self.record("bibliografía", (tag, a.get("id")), line)
        if tag == "a":
            href = a.get("href", "")
            if href.startswith("#"):
                self.record("cita o enlace interno", unquote(href), line)
            elif href and a.get("id") != "p52-lang-toggle" and (
                "doi.org/" in href.lower() or any(t == "cite" for t, *_ in self.stack)
                or a.get("role") in ("doc-biblioref", "doc-biblioentry") or self.biblio_depths
            ):
                self.record("bibliografía", href, line)
        if tag not in VOID_TAGS and (a.get("role") in ("doc-bibliography", "doc-biblioentry", "doc-biblioref") or re.search(
            r"(?:^|[\s_-])(?:bibliograf\w*|references|refs|sources|fuentes|ref\d+)(?:$|[\s_-])",
            (a.get("id", "") + " " + a.get("class", "")).lower()
        )):
            self.biblio_depths.add(len(self.stack))

    def _fill_cell(self):
        for depth in range(len(self.stack), 0, -1):
            if self.stack[depth - 1][0] in ("td", "th"):
                self.filled_cells.add(depth)
                break

    def handle_data(self, data):
        if self.stack and self.stack[-1][1] == "omit":
            return
        if data.strip():
            if self.visible_versions:
                self._open_badge()
            self.leading_link = False
            self._fill_cell()
        if self.hidden_depth is None:
            for _, chunks in self.visible_versions.values():
                chunks.append(data)
        if self.math_depth and data.strip():
            self.record("fórmula MathML", ("texto", _formula(data, self.lang)), self.getpos()[0])
        # Reservar el salto de página como separador interno para llamadas.
        self._collect_text(data.replace("\f", "\v"))

    def _collect_text(self, data):
        # La fórmula abarca también el texto de sus bloques descendientes.
        collected = False
        for _, role, _, chunks in reversed(self.stack):
            if role in ("sup", "note"):
                chunks.append(data)
                return
            # Cada fórmula conserva la expresión completa para el cotejo estricto.
            # Solo el bloque más próximo cuenta las cifras de este tramo.
            if role == "formula-inline":
                chunks.append(data)
                continue
            if role == "formula" and not collected:
                self.formula_numbers[id(chunks)].append(data)
            if role == "formula" or (role == "text" and not collected):
                chunks.append(data)
                collected = True
        if not collected and not any(t in ("head", "title") for t, *_ in self.stack):
            if self.loose_line is None and (data.strip() or isinstance(data, _Note)):
                self.loose_line = self.getpos()[0]
            self.loose_text.append(data)

    def handle_endtag(self, tag):
        if tag in VOID_TAGS or not self.stack or self.stack[-1][0] != tag:
            return  # El validador individual informa de etiquetas mal anidadas.
        depth = len(self.stack)
        if self.hidden_depth == depth:
            self.hidden_depth = None
        if tag == "a":
            self.leading_link = False
        self.biblio_depths.discard(depth)
        _, role, line, chunks = self.stack.pop()
        if role == "omit":
            return
        if self.math_depth:
            self.record("fórmula MathML", "/" + tag, line)
            if tag == "math":
                self.math_depth -= 1
        version_block = depth in self.visible_versions
        if version_block:
            region, parts = self.visible_versions.pop(depth)
            for match in _VERSION.finditer("".join(parts)):
                self.versions.setdefault(region, set()).add(match[1])
        if role == "badge":
            return  # La insignia no tenía texto propio.
        if role in ("sup", "note"):
            # Un exponente puede llevar su propia llamada. Conservar ambos
            # valores sin convertir la llamada en una cifra del exponente.
            nested = [part for part in chunks if isinstance(part, _Note)]
            value = "".join(part for part in chunks if not isinstance(part, _Note)).strip()
            if role == "note":
                numbers = tuple(_quantities(value, self.lang))
                value = _Note(numbers) if numbers else "\v"
            elif re.fullmatch(r"[+−-]?\s*\d+", value):
                value = "^{" + "".join(value.split()).replace("−", "-") + "}"
            self._collect_text(value)
            for note in nested:
                self._collect_text(note)
            return
        if role in ("formula-inline", "badge-inline"):
            for _, parent, _, parts in reversed(self.stack):
                if parent == "formula":
                    self.formula_numbers[id(parts)].append(None)
                    break
        if role:
            for _, parts in self.visible_versions.values():
                parts.append(" ")
        if tag in ("td", "th"):
            self.record("tabla", depth in self.filled_cells, line)
            self.filled_cells.discard(depth)
        if tag in ("section", "article", "details", "aside", "ul", "ol", "dl"):
            self._flush_loose_text()
            self.record("estructura", "/" + tag, line)
            if tag in ("section", "article", "details", "aside"):
                self.section += 1
        if tag in ("table", "tr", "thead", "tbody", "tfoot"):
            self.record("tabla", "/" + tag, line)
        if role:
            self._record_block(tag, role, line, chunks, version_block)

    def _record_block(self, tag, role, line, chunks, version_block=False, *, partial=False, inline=None):
        raw = "".join(chunks)
        # Para la ecuación completa guardar cada tramo y la lista del hijo en línea.
        # El analizador rellenará esa lista antes de cerrar el bloque exterior.
        if inline is not None:
            self.equations.setdefault(id(chunks), []).append((raw, inline))
            text = ""
        else:
            prefix = self.equations.pop(id(chunks), [])
            text = ("".join(before + "".join(child) for before, child in prefix) + raw).strip()
        if role in ("formula", "formula-inline"):
            self.record("fórmula", _formula(text, self.lang), line)
        elif role == "text":
            if re.fullmatch(r"\w+(?:\([^=]*\))?\s*=[^=]+", text):
                # Si el bloque incluye una explicación traducible, conservar los
                # operadores de la expresión inicial. Las cifras se cotejan aparte.
                parts = _split_explanation(text)
                prose = re.search(r"\b[^\W\d_]{3,}\s+[^\W\d_]{3,}\b", text)
                if prose and len(parts) > 1 and not re.search(
                        r"\b[^\W\d_]{3,}\s+[^\W\d_]{2,}\b", parts[0]):
                    signature = _formula(parts[0], self.lang)
                elif (prose and len(parts) > 1) or re.match(
                        r"(?:[^\W\d_]{3,}\s*=\s*\d+\s+·\s+[^\W\d_]{3,}|\d+[x×]\s*=\s*[^\W\d_]{3,}\s)", text):
                    signature = tuple(re.findall(r"[=+*/×÷·^<>≤≥±-]", parts[0].replace("−", "-")))
                else:
                    signature = _formula(text, self.lang)
                self.record("fórmula", signature, line)
        if role in ("text", "formula"):
            parts = self.formula_numbers.pop(id(chunks)) if role == "formula" else chunks
            self._record_numbers(tag, line, parts, version_block, partial=partial)

    def _record_numbers(self, tag, line, parts, version_block=False, *, partial=False):
        # El cotejo numérico procesa cada tramo una sola vez en orden de lectura.
        raw = _formula_amounts(parts)
        notes = [part.numbers for part in parts if isinstance(part, _Note)]
        text = raw.strip()
        if "\f" in raw:
            # Recortar la sangría y los saltos exteriores como de costumbre,
            # pero reponer las llamadas que strip considera espacios.
            start = len(raw) - len(raw.lstrip())
            left = raw.count("\f", 0, start)
            right = raw.count("\f", start + len(text))
            text = "\f" * left + text + "\f" * right
        if self.visible_versions or version_block:
            # Una versión no puede absorber el separador de una llamada.
            text = "\f".join(_VERSION.sub(" ", part) for part in text.split("\f"))
        values = _numbers(text, self.lang, tag, notes)
        if values or (not partial and (tag in ("td", "th") or (self.strict and tag == "p"))):
            self.record("cifras/unidades", (tag, values), line)


def _document_diff(name_a, a, name_b, b, strict):
    findings = []
    left, right = a["document"], b["document"]
    for kind in sorted(left.items.keys() | right.items.keys()):
        x, y = left.items.get(kind, []), right.items.get(kind, [])
        for i in range(max(len(x), len(y))):
            if i >= len(x) or i >= len(y) or x[i][0] != y[i][0]:
                la = f"L{x[i][1]}" if i < len(x) else "ausente"
                lb = f"L{y[i][1]}" if i < len(y) else "ausente"
                findings.append(f"TRA-05: {kind}, elemento {i+1} ({name_a} {la}, {name_b} {lb})")
                break
    if strict:
        for name, meta in ((name_a, a), (name_b, b)):
            if meta["json_ld_incomplete"]:
                findings.append(f"SIN ACCESO: versión JSON-LD incompleta en {name}")
                continue
            versions = {re.sub(r"(?i)^v\.?\s*", "", v) for v in meta["versions"]}
            if not versions:
                findings.append(f"TRA-05: falta versión JSON-LD en {name}")
            visible = meta["document"].versions
            for role, values in (("cabecera", visible.get("header", set())),
                                 ("pie", visible.get("footer", set()))):
                if not values:
                    findings.append(f"TRA-05: falta versión de {role} en {name}")
                elif values != versions or len(values) != 1:
                    findings.append(f"TRA-05: versión de {role} distinta o ambigua respecto a JSON-LD en {name}")
    return findings


def inspect_html(path, *, check_js=False, notes=None, strict_pair=False, pair_numbers=False):
    checks = SvgChecks()
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        checks.findings.append("COD-03: HTML vacío")
    check_private_paths(text, checks.findings)
    parser = HtmlChecksParser(checks)
    parser.feed(text)
    parser.close()
    parser.finalize()
    if notes is not None:
        notes.extend(f"{path.name}: {msg}" for msg in parser.blogger_notes)
    if parser.svg_depth:
        checks.findings.append("SVG en HTML sin cierre")
    if check_js:
        if notes is not None:
            count = len(parser.inline_js_blocks)
            scope = f"Bloques de JS embebido: {count}" if count else "JS embebido: NO APLICABLE (0 bloques)"
            notes.append(f"{path.name}: {scope}. Scripts externos fuera del análisis: {parser.external_scripts}")
        check_js_syntax(parser.inline_js_blocks, checks.findings)
    languages = parser.html_languages | parser.json_ld_languages
    meta = {
        "ids": set(checks.ids.keys()),
        "svg_count": parser.svg_count,
        "style_count": parser.style_count,
        "inline_js_count": len(parser.inline_js_blocks),
        "img_srcs": Counter(parser.img_srcs),
        "json_ld_count": len(parser.json_ld_objects),
        "json_ld_incomplete": parser.json_ld_incomplete,
        "root_lang": parser.root_lang,
        "languages": languages,
        "versions": set(parser.versions),
    }
    if strict_pair or pair_numbers:
        lang = next(iter(languages)) if len(languages) == 1 else None
        meta["document"] = _Document(text, lang, strict_pair)
        meta["strict_pair"] = strict_pair
    return checks.results(), meta


def _diff_pair_meta(name_a, meta_a, name_b, meta_b):
    pair_findings = []

    only_a = sorted(meta_a["ids"] - meta_b["ids"])
    only_b = sorted(meta_b["ids"] - meta_a["ids"])
    if only_a:
        pair_findings.append(f"TRA-01: IDs solo en {name_a} ({len(only_a)}): {', '.join(only_a[:8])}")
    if only_b:
        pair_findings.append(f"TRA-01: IDs solo en {name_b} ({len(only_b)}): {', '.join(only_b[:8])}")

    if meta_a["svg_count"] != meta_b["svg_count"]:
        pair_findings.append(
            f"TRA-01: distinto número de SVG ({name_a}={meta_a['svg_count']} vs {name_b}={meta_b['svg_count']})"
        )
    if meta_a["img_srcs"] != meta_b["img_srcs"]:
        pair_findings.append("TRA-01: las fuentes src de <img> no coinciden entre pares")
    ld_incomplete = meta_a["json_ld_incomplete"] or meta_b["json_ld_incomplete"]
    if meta_a["json_ld_count"] != meta_b["json_ld_count"]:
        if ld_incomplete:
            pair_findings.append("SIN ACCESO: bloques JSON-LD sin comprobar por límite de anidación")
        else:
            pair_findings.append(
                f"TRA-01: distinto número de bloques JSON-LD ({meta_a['json_ld_count']} vs {meta_b['json_ld_count']})"
            )

    if not meta_a["languages"] or not meta_b["languages"]:
        missing_unreadable = (
            (not meta_a["languages"] and meta_a["json_ld_incomplete"])
            or (not meta_b["languages"] and meta_b["json_ld_incomplete"])
        )
        if missing_unreadable:
            pair_findings.append("SIN ACCESO: idioma sin comprobar por JSON-LD incompleto")
        else:
            pair_findings.append("TRA-01: falta idioma declarado en una o ambas ediciones")
    elif meta_a["languages"] == meta_b["languages"]:
        pair_findings.append(
            f"TRA-01: ambos archivos declaran el mismo idioma ({', '.join(sorted(meta_a['languages']))})"
        )

    if meta_a["versions"] != meta_b["versions"]:
        if ld_incomplete:
            pair_findings.append("SIN ACCESO: versión sin comprobar por JSON-LD incompleto")
        else:
            pair_findings.append(
                f"TRA-01: versión distinta o ausente ({sorted(meta_a['versions'])} frente a {sorted(meta_b['versions'])})"
            )

    if "document" in meta_a and "document" in meta_b:
        pair_findings.extend(_document_diff(name_a, meta_a, name_b, meta_b, meta_a["strict_pair"]))
    return sanitize_findings(pair_findings)


def compare_pair(path_a, path_b, *, check_js=False, notes=None, strict_pair=False, pair_numbers=False):
    """Comprueba paridad estructural básica entre dos ediciones HTML (p. ej. ES/EN)."""
    options = dict(check_js=check_js, notes=notes, strict_pair=strict_pair, pair_numbers=pair_numbers)
    findings_a, meta_a = inspect_html(path_a, **options)
    findings_b, meta_b = inspect_html(path_b, **options)
    return findings_a, findings_b, _diff_pair_meta(path_a.name, meta_a, path_b.name, meta_b)


def compare_base(current_path, base_path, *, strict=False, inspected=None):
    """Detecta pérdidas de IDs, scripts, estilos o cambio de idioma respecto a una base previa."""
    try:
        if current_path.resolve() == base_path.resolve():
            return ["COD-03: --base apunta al mismo archivo que el candidato"]
    except OSError:
        pass
    # La CLI ya intentó leer el candidato. Solo la llamada independiente
    # debe inspeccionarlo aquí. Una lectura fallida no se repite.
    if inspected is None:
        _, current = inspect_html(current_path)
    elif current_path in inspected:
        current = inspected[current_path]
    else:
        return ["SIN ACCESO: cotejo incompleto"]
    base_findings, base = inspect_html(base_path)
    findings = [
        f"SIN ACCESO: base incompleta ({item})" if item.startswith("SIN ACCESO") else f"Base no válida: {item}"
        for item in base_findings
    ]
    if not base["ids"] and not base["inline_js_count"] and not base["style_count"] and not findings:
        return ["SIN ACCESO: la base no contiene IDs, JavaScript ni estilos que comparar"]
    if base["languages"] and not current["languages"]:
        if current["json_ld_incomplete"]:
            findings.append("SIN ACCESO: idioma del candidato sin comprobar por JSON-LD incompleto")
        else:
            findings.append("COD-03: desapareció el idioma declarado respecto a la base")
    elif base["languages"] and current["languages"] and base["languages"] != current["languages"]:
        findings.append("COD-03: la base y el candidato declaran idiomas distintos")
    missing = sorted(base["ids"] - current["ids"])
    if missing:
        findings.append(f"COD-03: IDs ausentes respecto a la base ({len(missing)}): {', '.join(missing[:8])}")
    if base["inline_js_count"] and not current["inline_js_count"]:
        findings.append("COD-03: desapareció todo el JavaScript embebido de la base")
    if base["style_count"] and not current["style_count"]:
        findings.append("COD-03: desaparecieron todos los bloques <style> de la base")
    if strict:
        for key, label in (("inline_js_count", "JavaScript embebido"), ("style_count", "style")):
            if 0 < current[key] < base[key]:
                findings.append(f"COD-03: reducción de bloques {label} respecto a la base ({base[key]} → {current[key]})")
    return sanitize_findings(findings)


def validate(path, *, check_js=False, notes=None):
    suffix = path.suffix.lower()
    if suffix in (".html", ".htm"):
        findings, _ = inspect_html(path, check_js=check_js, notes=notes)
        return findings
    if check_js and notes is not None:
        notes.append(f"{path.name}: --check-js NO APLICABLE (solo HTML)")
    checks = SvgChecks()
    if suffix in (".xml", ".svg"):
        data = path.read_bytes()
        # ElementTree parses XML's declared encoding; decode the source as well
        # so comments and other non-DOM material are not silently skipped.
        encoding = "utf-8-sig"
        if data.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
            encoding = "utf-32"
        elif data.startswith((b"\xff\xfe", b"\xfe\xff")):
            encoding = "utf-16"
        elif data.startswith(b"\x00<"):
            encoding = "utf-16-be"
        elif data.startswith(b"<\x00"):
            encoding = "utf-16-le"
        else:
            declared = re.match(rb'<\?xml[^>]*\bencoding\s*=\s*["\']([A-Za-z0-9_.-]+)["\']', data[:512])
            if declared:
                encoding = declared.group(1).decode("ascii")
        try:
            text = data.decode(encoding)
        except (UnicodeError, LookupError):
            checks.findings.append("COD-03: codificación XML o SVG inválida o desconocida")
            return checks.results()
        if suffix == ".xml" and not re.match(r"<\?xml\s", text):
            checks.findings.append("REG-09: la declaración XML debe abrir la primera línea")
        check_private_paths(text, checks.findings)
        try:
            root = ElementTree.fromstring(data)
        except RecursionError:
            checks.findings.append("SIN ACCESO: XML supera el límite de anidación de Python")
            return checks.results()
        if suffix == ".svg" and root.tag not in ("svg", SVG_NS + "svg"):
            checks.findings.append("El elemento raíz del archivo SVG debe ser svg")
        inspect_xml(root, checks, is_xml=(suffix == ".xml"))
    else:
        raise ValueError("formato no admitido (usa .xml, .svg, .html o .htm)")
    return checks.results()


def inspect_xml(element, checks, in_svg=False, is_xml=False):
    stack = [(element, in_svg)]
    while stack:
        elem, cur_svg = stack.pop()
        tag = elem.tag.rsplit("}", 1)[-1]
        cur_svg = cur_svg or tag == "svg"
        checks.inspect(tag, elem.attrib, cur_svg)
        for attr_name, attr_val in elem.attrib.items():
            if "cdn.jsdelivr.net" in attr_val.lower():
                _check_attr_jsdelivr(tag, attr_name, attr_val, checks.findings)
            check_private_paths(attr_val, checks.findings)
        for value in (elem.text, elem.tail):
            if value:
                check_private_paths(value, checks.findings)
                if "cdn.jsdelivr.net" in value.lower():
                    check_jsdelivr(value, checks.findings)
        if is_xml and tag == "script" and elem.text:
            cleaned = URL_SCHEME.sub("", elem.text)
            if XML_LINE_COMMENT.search(cleaned):
                checks.findings.append("GOV-04/REG-09: comentario '//' dentro de <script> en tema XML")
        for child in reversed(list(elem)):
            stack.append((child, cur_svg))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="Archivos XML, SVG o HTML")
    parser.add_argument("--check-js", action="store_true", help="Comprueba sintaxis de <script> embebidos con node --check")
    parser.add_argument("--pair", type=Path, help="Archivo HTML hermano (p. ej. edición EN) para comprobar paridad estructural")
    parser.add_argument("--base", type=Path, help="Archivo HTML anterior del mismo idioma para detectar pérdidas")
    parser.add_argument("--strict-base", action="store_true", help="Con --base, exigir también no reducir el número de bloques JS/style")
    parser.add_argument("--strict-pair", action="store_true", help="Con --pair, cotejar integridad documental, cifras y versiones")
    parser.add_argument("--pair-numbers", action="store_true", help="Con --pair, añadir solo el cotejo de cifras y unidades")
    args = parser.parse_args(argv)
    if (args.strict_pair or args.pair_numbers) and not args.pair:
        print("--strict-pair y --pair-numbers requieren --pair.", file=sys.stderr)
        return 2
    if args.strict_base and not args.base:
        print("--strict-base requiere --base.", file=sys.stderr)
        return 2

    all_paths = args.files + [p for p in (args.pair, args.base) if p]
    if any(p.suffix.lower() not in (".html", ".htm", ".xml", ".svg") for p in all_paths):
        print("Formatos admitidos: HTML, XML y SVG.", file=sys.stderr)
        return 2
    if (args.pair or args.base) and (
        len(args.files) != 1 or any(p.suffix.lower() not in (".html", ".htm") for p in all_paths)
    ):
        print("--pair y --base requieren exactamente un HTML principal y comparaciones HTML.", file=sys.stderr)
        return 2

    states = set()
    notes = []

    def report(label, findings, ok_msg):
        if not findings:
            print(f"{label}: {ok_msg}")
            return
        for finding in findings:
            states.add(2 if finding.startswith("SIN ACCESO") else 1)
            print(f"{label}: {finding}", file=sys.stderr)

    for path in args.files:
        metas = {}
        documents = (path, args.pair) if args.pair else (path,)
        for p in documents:
            try:
                if args.pair or args.base:
                    findings, metas[p] = inspect_html(p, check_js=args.check_js, notes=notes,
                                                     strict_pair=args.strict_pair, pair_numbers=args.pair_numbers)
                else:
                    findings = validate(p, check_js=args.check_js, notes=notes)
                report(p.name, findings, "comprobaciones estáticas correctas")
            except OSError as error:
                report(p.name, [f"SIN ACCESO: {type(error).__name__}"], "")
            except (ValueError, LookupError, ElementTree.ParseError) as error:
                report(p.name, sanitize_findings([str(error)]), "")

        if args.pair:
            if path in metas and args.pair in metas:
                fp = _diff_pair_meta(path.name, metas[path], args.pair.name, metas[args.pair])
                report(f"PARIDAD ({path.name} <-> {args.pair.name})", fp, "paridad estructural correcta")
            else:
                report(f"PARIDAD ({path.name} <-> {args.pair.name})", ["SIN ACCESO: cotejo incompleto"], "")

        if args.base:
            try:
                fb = compare_base(path, args.base, strict=args.strict_base, inspected=metas)
                report(f"CONSERVACIÓN ({path.name} vs {args.base.name})", fb, "sin pérdidas detectadas en los controles solicitados")
            except OSError as error:
                report("CONSERVACIÓN", [f"SIN ACCESO: {type(error).__name__}"], "")
            except (ValueError, LookupError) as error:
                report("CONSERVACIÓN", sanitize_findings([str(error)]), "")

    for note in notes:
        print(note)

    return 1 if 1 in states else (2 if 2 in states else 0)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
