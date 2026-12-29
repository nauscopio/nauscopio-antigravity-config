#!/usr/bin/env python3
"""Automated technical, SEO, mirror, and catalog auditor for Nauscopio (V11.2.3, HTTP revision 2026-12-12).

Zero-dependency core using Python 3.12 standard library, with optional
Playwright support (`--browser`) for Desktop (1280x900) and Mobile (375x812)
DOM/console checks.
"""

from __future__ import annotations

import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
from typing import Any, Iterator
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


DEFAULT_SITEMAP = "https://nauscopio.blogspot.com/sitemap-pages.xml"
DEFAULT_BASE_URL = "https://nauscopio.blogspot.com"
USER_AGENT = "NauscopioAuditor/11.2.3 (+https://nauscopio.blogspot.com)"

KIOSCO_SLUGS = {
    "kiosko.html",
    "inversion.html",
    "revistas.html",
    "cultura.html",
    "bitacoras.html",
    "activismo.html",
}

INDEX_SPECS: dict[str, tuple[str, str]] = {
    "indice-informes-tecnicos.html": ("audio", "es"),
    "index-of-audio-technical-reports.html": ("audio", "en"),
    "indice-de-historia-y-economia.html": ("historia", "es"),
    "index-history-and-economy.html": ("historia", "en"),
    "indice-ia-y-sistemas.html": ("ia", "es"),
    "index-ia-and-systems.html": ("ia", "en"),
}

FRONT_PAGES: dict[str, str] = {
    "portada.html": "es",
    "front-page.html": "en",
}

NON_ORPHAN_EXEMPT_SLUGS = {
    *KIOSCO_SLUGS,
    *INDEX_SPECS.keys(),
    *FRONT_PAGES.keys(),
    "sobre-maty.html",
    "about-maty.html",
    "klangton-grand-diamond-2-wege.html",  # Excepción editorial: versión DE sin índice alemán
}

SHA40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
JSDELIVR_RE = re.compile(
    r"cdn\.jsdelivr\.net/gh/nauscopio/nauscopio-assets@([^/\"'\s]+)",
    re.IGNORECASE,
)
ISO_TZ_RE = re.compile(r"(Z|[+-]\d{2}:\d{2})$")
ISO_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO_DATETIME_TZ_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$"
)
FILTER_TOTAL_RE = re.compile(r"\b(?:Todos|All|Tots|Alle)\s*\((\d+)\)", re.IGNORECASE)
VISIBLE_MARKER_RE = re.compile(r"(\[\[|\bTODO\b|(?i:\bpendiente de redactar\b))")
COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")


@dataclass
class Finding:
    rule_id: str
    severity: str  # P0, P1, P2, P3
    kind: str      # defecto probado, riesgo, mejora, pendiente
    url: str
    message: str
    evidence: str = ""


@dataclass
class PhaseResult:
    phase: str
    status: str    # VERIFICADO, FALLIDO, NO EJECUTADO, SIN ACCESO, NO APLICABLE
    detail: str
    required: bool = True


@dataclass
class PageAudit:
    url: str
    final_url: str = ""
    status_code: int = 0
    error: str = ""
    is_kiosco: bool = False
    html_lang: str = ""
    p52_lang: str = ""
    canonical: str = ""
    hreflangs: list[tuple[str, str]] = field(default_factory=list)
    og_image: str = ""
    twitter_image: str = ""
    og_image_count: int = 0
    twitter_image_count: int = 0
    jsdelivr_refs: list[tuple[str, str]] = field(default_factory=list)
    json_ld_count: int = 0
    has_part_count: int | None = None
    indice_cards: int = 0
    filter_pills_total: int | None = None
    source_counts: dict[str, Any] | None = None
    lang_toggle_href: str = ""
    internal_p_links: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    browser: dict[str, Any] = field(default_factory=dict)


def normalize_url(url: str) -> str:
    """Normalize a URL by stripping fragment and trailing slash on non-root paths."""
    parsed = urlparse(url.strip())
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, "", "", ""))


def slug_from_url(url: str) -> str:
    """Return the final path segment (e.g. 'portada.html') from a URL."""
    path = urlparse(url).path.rstrip("/")
    if not path:
        return ""
    return path.rsplit("/", 1)[-1].lower()


def is_kiosco_url(url: str) -> bool:
    """Check whether URL corresponds to a legacy Kiosco directory page."""
    return slug_from_url(url) in KIOSCO_SLUGS


def strip_html_comments(html: str) -> str:
    """Remove HTML comments before parsing visible DOM (COD-03)."""
    return COMMENT_RE.sub("", html)


def _attr_map(attrs: list[tuple[str, str | None]]) -> dict[str, str]:
    return {k.lower(): (v if v is not None else "") for k, v in attrs}


def _has_class(attr_dict: dict[str, str], cls_name: str) -> bool:
    classes = attr_dict.get("class", "").split()
    return cls_name in classes


def _web_authority(parsed) -> str | None:
    """Host y puerto efectivo para comparar enlaces HTTP del mismo sitio."""
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None:
        return None
    try:
        port = parsed.port
    except ValueError:
        return None
    host = parsed.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    if port is None or port == (443 if parsed.scheme == "https" else 80):
        return host
    return f"{host}:{port}"


def _catalogue_key(url: str) -> str:
    parsed = urlparse(url)
    authority = _web_authority(parsed)
    return normalize_url(parsed._replace(netloc=authority).geturl() if authority else url)


class PageParser(HTMLParser):
    """Single-pass HTML parser extracting Nauscopio DOM, SEO, and catalog signals."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, site_url: str | None = None) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        site = urlparse(site_url or base_url)
        self.site = (site.scheme, _web_authority(site))
        self.html_lang: str = ""
        self.p52_lang: str = ""
        self.canonical: str = ""
        self.hreflangs: list[tuple[str, str]] = []
        self.og_image: str = ""
        self.twitter_image: str = ""
        self.og_images: list[str] = []
        self.twitter_images: list[str] = []
        self.json_ld_blocks: list[str] = []
        self.source_counts_raw: str = ""
        self.svg_height_auto: int = 0
        self.broken_imgs: list[str] = []
        self.h1_in_p52: int = 0
        self.empty_h3_count: int = 0
        self.div_role_nav_count: int = 0
        self.jsdelivr_unpinned: list[str] = []
        self.jsdelivr_refs: list[tuple[str, str]] = []
        self.affiliate_links: list[str] = []
        self.internal_p_links: list[str] = []
        self.http_external_links: list[str] = []
        self.blank_without_noopener: list[str] = []
        self.lang_toggle_href: str = ""
        self.indice_cards: int = 0
        self.filter_pills_texts: list[str] = []
        self.visible_markers: list[str] = []

        # Each level inherits marker exclusion. Keep the document level on stray closes.
        self._marker_exclusions: list[bool] = [False]
        self._p52_depth: int = 0
        self._filter_pills_depth: int = 0
        self._in_json_ld: bool = False
        self._json_ld_buf: list[str] = []
        self._in_source_counts: bool = False
        self._source_counts_buf: list[str] = []
        self._in_h3: bool = False
        self._h3_buf: list[str] = []

    _IGNORED_TAGS = frozenset({"script", "style", "code", "pre"})
    _VOID_TAGS: frozenset[str] = frozenset(
        {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    )

    def _check_jsdelivr(self, url_val: str) -> None:
        if not url_val:
            return
        for match in JSDELIVR_RE.finditer(url_val):
            ref = match.group(1)
            self.jsdelivr_refs.append((ref, url_val))
            if not SHA40_RE.match(ref):
                self.jsdelivr_unpinned.append(f"{ref} ({url_val})")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        ad = _attr_map(attrs)
        is_void = t in self._VOID_TAGS
        if not is_void:
            self._marker_exclusions.append(self._marker_exclusions[-1] or t in self._IGNORED_TAGS)

        if t == "html" and not self.html_lang:
            self.html_lang = ad.get("lang", "").strip()

        if t == "div":
            if ad.get("id") == "p52-report":
                self._p52_depth = 1
                self.p52_lang = ad.get("lang", "").strip()
            elif self._p52_depth > 0:
                self._p52_depth += 1

            if ad.get("role", "").lower() == "navigation":
                self.div_role_nav_count += 1

        if not is_void:
            if self._filter_pills_depth > 0:
                self._filter_pills_depth += 1
            elif _has_class(ad, "na-filter-pills"):
                self._filter_pills_depth = 1

        if _has_class(ad, "indice-card") or _has_class(ad, "ai-index-card"):
            self.indice_cards += 1

        if t == "link":
            rel_tokens = set(ad.get("rel", "").lower().split())
            href = ad.get("href", "").strip()
            self._check_jsdelivr(href)
            if "canonical" in rel_tokens and not self.canonical:
                self.canonical = href
            if "alternate" in rel_tokens and "hreflang" in ad:
                self.hreflangs.append((ad.get("hreflang", "").strip(), href))

        elif t == "meta":
            prop = ad.get("property", "").lower()
            name = ad.get("name", "").lower()
            content = ad.get("content", "").strip()
            if prop == "og:image" and content:
                self.og_images.append(content)
                if not self.og_image:
                    self.og_image = content
            if (name == "twitter:image" or prop == "twitter:image") and content:
                self.twitter_images.append(content)
                if not self.twitter_image:
                    self.twitter_image = content

        elif t == "script":
            src = ad.get("src", "").strip()
            self._check_jsdelivr(src)
            if ad.get("type", "").lower() == "application/ld+json":
                self._in_json_ld = True
                self._json_ld_buf = []
            elif ad.get("id") == "nauscopio-source-counts":
                self._in_source_counts = True
                self._source_counts_buf = []

        elif t == "svg":
            if ad.get("height", "").strip().lower() == "auto":
                self.svg_height_auto += 1

        elif t == "img":
            src = ad.get("src", "").strip()
            if src.lower() in ("", "null", "undefined"):
                self.broken_imgs.append(src or "(missing src)")

        elif t == "h1":
            if self._p52_depth > 0:
                self.h1_in_p52 += 1

        elif t == "h3":
            self._in_h3 = True
            self._h3_buf = []

        elif t == "a":
            href = ad.get("href", "").strip()
            if ad.get("id") == "p52-lang-toggle":
                self.lang_toggle_href = href
            if href:
                parsed = urlparse(urljoin(self.base_url, href))
                authority = _web_authority(parsed)
                internal = authority is not None and (parsed.scheme, authority) == self.site
                if internal and parsed.path.startswith("/p/") and not href.startswith(("#", "?")):
                    self.internal_p_links.append(parsed.geturl())
                if parsed.scheme in ("http", "https") and not internal:
                    qs = parse_qs(parsed.query)
                    bad_params = [k for k in qs if k.lower() == "tag" or k.lower().startswith("utm_")]
                    if bad_params:
                        self.affiliate_links.append(href)
                    if parsed.scheme == "http":
                        self.http_external_links.append(href)
                if ad.get("target", "").lower() == "_blank":
                    rel_tokens = set(ad.get("rel", "").lower().split())
                    if "noopener" not in rel_tokens:
                        self.blank_without_noopener.append(href)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self._VOID_TAGS:
            return
        # A mismatched close still removes exactly one open level.
        if len(self._marker_exclusions) > 1:
            self._marker_exclusions.pop()

        if t == "div" and self._p52_depth > 0:
            self._p52_depth -= 1

        if self._filter_pills_depth > 0:
            self._filter_pills_depth -= 1

        if t == "script":
            if self._in_json_ld:
                self.json_ld_blocks.append("".join(self._json_ld_buf).strip())
                self._in_json_ld = False
                self._json_ld_buf = []
            if self._in_source_counts:
                self.source_counts_raw = "".join(self._source_counts_buf).strip()
                self._in_source_counts = False
                self._source_counts_buf = []

        if t == "h3" and self._in_h3:
            if not "".join(self._h3_buf).strip():
                self.empty_h3_count += 1
            self._in_h3 = False
            self._h3_buf = []

    def handle_data(self, data: str) -> None:
        if self._in_json_ld:
            self._json_ld_buf.append(data)
            return
        if self._in_source_counts:
            self._source_counts_buf.append(data)
            return
        if self._in_h3:
            self._h3_buf.append(data)
        if self._filter_pills_depth > 0:
            self.filter_pills_texts.append(data)

        if not self._marker_exclusions[-1]:
            m = VISIBLE_MARKER_RE.search(data)
            if m:
                self.visible_markers.append(m.group(1))


def _inspect_json_ld(obj: Any, issues: list[str]) -> int | None:
    """Validate JSON-LD nodes and return CollectionPage.hasPart count if present."""
    has_part_count: int | None = None
    nodes: list[dict[str, Any]] = []
    if isinstance(obj, dict):
        if isinstance(obj.get("@graph"), list):
            nodes.extend(n for n in obj["@graph"] if isinstance(n, dict))
        nodes.append(obj)
    elif isinstance(obj, list):
        nodes.extend(n for n in obj if isinstance(n, dict))

    for node in nodes:
        for date_key in ("datePublished", "dateModified"):
            val = node.get(date_key)
            if isinstance(val, str) and val.strip():
                val_s = val.strip()
                if ISO_DATE_ONLY_RE.fullmatch(val_s) or ISO_DATETIME_TZ_RE.fullmatch(val_s):
                    try:
                        if not ISO_DATE_ONLY_RE.fullmatch(val_s) and val_s[-1] != "Z":
                            if int(val_s[-2:]) >= 60 or int(val_s[-5:-3]) >= 24:
                                raise ValueError("invalid timezone offset")
                        datetime.fromisoformat(val_s.replace("Z", "+00:00"))
                    except ValueError:
                        issues.append(f"{date_key} con fecha/hora calendárica inválida: {val}")
                    continue
                if "T" in val_s and not ISO_TZ_RE.search(val_s):
                    issues.append(f"{date_key} con hora pero sin zona horaria ISO 8601: {val}")
                else:
                    issues.append(f"{date_key} con formato ISO 8601 inválido: {val}")
        if node.get("@type") == "CollectionPage" and isinstance(node.get("hasPart"), list):
            has_part_count = len(node["hasPart"])
    return has_part_count


def analyze_page_html(
    url: str,
    html: str,
    status_code: int = 200,
    final_url: str | None = None,
    is_kiosco: bool | None = None,
) -> PageAudit:
    """Run all single-page V11.2.3 checks against raw HTML and HTTP status."""
    kiosco = is_kiosco if is_kiosco is not None else is_kiosco_url(url)
    audit = PageAudit(
        url=url,
        final_url=final_url or url,
        status_code=status_code,
        is_kiosco=kiosco,
    )

    if status_code != 200:
        audit.findings.append(
            Finding(
                rule_id="COD-07.B",
                severity="P1",
                kind="defecto probado",
                url=url,
                message=f"Respuesta HTTP {status_code} (esperado 200)",
                evidence=f"status={status_code}, final_url={audit.final_url}",
            )
        )
        return audit

    cleaned = strip_html_comments(html)
    parser = PageParser(audit.final_url, audit.url)
    parser.feed(cleaned)
    parser.close()

    audit.html_lang = parser.html_lang
    audit.p52_lang = parser.p52_lang
    audit.canonical = parser.canonical
    audit.hreflangs = parser.hreflangs
    audit.og_image = parser.og_image
    audit.twitter_image = parser.twitter_image
    audit.og_image_count = len(parser.og_images)
    audit.twitter_image_count = len(parser.twitter_images)
    audit.jsdelivr_refs = parser.jsdelivr_refs
    audit.json_ld_count = len(parser.json_ld_blocks)
    audit.indice_cards = parser.indice_cards
    audit.lang_toggle_href = parser.lang_toggle_href
    audit.internal_p_links = [
        _catalogue_key(link) for link in parser.internal_p_links
    ]

    if parser.filter_pills_texts:
        joined_pills = " ".join(parser.filter_pills_texts)
        m = FILTER_TOTAL_RE.search(joined_pills)
        if m:
            audit.filter_pills_total = int(m.group(1))

    if parser.source_counts_raw:
        try:
            audit.source_counts = json.loads(parser.source_counts_raw)
        except json.JSONDecodeError as exc:
            audit.findings.append(
                Finding(
                    rule_id="CNT-06",
                    severity="P1",
                    kind="defecto probado",
                    url=url,
                    message="JSON inválido en #nauscopio-source-counts",
                    evidence=str(exc),
                )
            )

    # COD-07.C: canonical & lang checks
    if not parser.canonical:
        audit.findings.append(
            Finding(
                rule_id="COD-07.C",
                severity="P1",
                kind="defecto probado",
                url=url,
                message="Falta <link rel=\"canonical\">",
            )
        )
    elif normalize_url(parser.canonical) != normalize_url(url):
        audit.findings.append(
            Finding(
                rule_id="COD-07.C",
                severity="P1",
                kind="defecto probado",
                url=url,
                message="Canonical no coincide exactamente con la URL del sitemap",
                evidence=f"canonical={parser.canonical} vs url={url}",
            )
        )

    if not kiosco and parser.p52_lang and parser.html_lang:
        if parser.html_lang.lower() != parser.p52_lang.lower():
            audit.findings.append(
                Finding(
                    rule_id="COD-07.C",
                    severity="P2",
                    kind="defecto probado",
                    url=url,
                    message="<html lang> no coincide con #p52-report lang",
                    evidence=f"html={parser.html_lang} vs p52={parser.p52_lang}",
                )
            )

    for hl, href in parser.hreflangs:
        if not href:
            audit.findings.append(
                Finding(
                    rule_id="COD-07.C",
                    severity="P1",
                    kind="defecto probado",
                    url=url,
                    message=f"<link rel=\"alternate\" hreflang=\"{hl}\"> sin atributo href",
                )
            )

    if not kiosco and (not parser.og_image or not parser.twitter_image):
        missing = [k for k, v in (("og:image", parser.og_image), ("twitter:image", parser.twitter_image)) if not v]
        audit.findings.append(
            Finding(
                rule_id="COD-07.C",
                severity="P2",
                kind="defecto probado",
                url=url,
                message=f"Faltan metadatos sociales: {', '.join(missing)}",
            )
        )

    if len(parser.og_images) > 1:
        audit.findings.append(
            Finding(
                rule_id="COD-05/REG-23",
                severity="P2",
                kind="defecto probado",
                url=url,
                message=f"Metadato og:image duplicado ({len(parser.og_images)})",
                evidence="; ".join(parser.og_images[:3]),
            )
        )

    if len(parser.twitter_images) > 1:
        audit.findings.append(
            Finding(
                rule_id="COD-05/REG-23",
                severity="P2",
                kind="defecto probado",
                url=url,
                message=f"Metadato twitter:image duplicado ({len(parser.twitter_images)})",
                evidence="; ".join(parser.twitter_images[:3]),
            )
        )

    # COD-07.F: JSON-LD
    for idx, block in enumerate(parser.json_ld_blocks, start=1):
        try:
            parsed_ld = json.loads(block)
        except json.JSONDecodeError as exc:
            audit.findings.append(
                Finding(
                    rule_id="COD-07.F",
                    severity="P1",
                    kind="defecto probado",
                    url=url,
                    message=f"Bloque JSON-LD #{idx} inválido",
                    evidence=str(exc),
                )
            )
            continue

        issues: list[str] = []
        hp = _inspect_json_ld(parsed_ld, issues)
        if hp is not None:
            audit.has_part_count = hp
        for issue in issues:
            audit.findings.append(
                Finding(
                    rule_id="COD-07.F",
                    severity="P2",
                    kind="defecto probado",
                    url=url,
                    message=issue,
                )
            )

    # COD-03 / REG-03: SVGs & broken images & structure
    if parser.svg_height_auto > 0:
        audit.findings.append(
            Finding(
                rule_id="COD-03/REG-03",
                severity="P2",
                kind="defecto probado",
                url=url,
                message=f"SVG con atributo XML inválido height=\"auto\" ({parser.svg_height_auto})",
            )
        )

    if parser.broken_imgs:
        audit.findings.append(
            Finding(
                rule_id="COD-03",
                severity="P1",
                kind="defecto probado",
                url=url,
                message=f"Imágenes <img> sin src válido ({len(parser.broken_imgs)})",
                evidence=", ".join(parser.broken_imgs[:5]),
            )
        )

    if not kiosco and parser.p52_lang and parser.h1_in_p52 != 1:
        audit.findings.append(
            Finding(
                rule_id="COD-03",
                severity="P2",
                kind="defecto probado",
                url=url,
                message=f"Se esperaba exactamente 1 <h1> dentro de #p52-report (encontrados: {parser.h1_in_p52})",
            )
        )

    if parser.empty_h3_count > 0:
        audit.findings.append(
            Finding(
                rule_id="COD-03",
                severity="P3",
                kind="defecto probado",
                url=url,
                message=f"Encabezados <h3> vacíos ({parser.empty_h3_count})",
            )
        )

    if parser.div_role_nav_count > 0:
        audit.findings.append(
            Finding(
                rule_id="COD-03",
                severity="P3",
                kind="mejora",
                url=url,
                message=f"Uso de <div role=\"navigation\"> en lugar de <nav> ({parser.div_role_nav_count})",
            )
        )

    # GOV-04: jsDelivr pinned to 40-char SHA
    if parser.jsdelivr_unpinned:
        audit.findings.append(
            Finding(
                rule_id="GOV-04",
                severity="P1",
                kind="defecto probado",
                url=url,
                message="Activo jsDelivr sin fijar a commit SHA completo de 40 caracteres",
                evidence="; ".join(parser.jsdelivr_unpinned[:3]),
            )
        )

    # CNT-01: affiliate/tracking & leftover markers
    if parser.affiliate_links:
        audit.findings.append(
            Finding(
                rule_id="CNT-01",
                severity="P2",
                kind="defecto probado",
                url=url,
                message=f"Enlaces externos con parámetros de referido/tracking ({len(parser.affiliate_links)})",
                evidence=", ".join(parser.affiliate_links[:3]),
            )
        )

    if parser.visible_markers:
        audit.findings.append(
            Finding(
                rule_id="CNT-01",
                severity="P2",
                kind="defecto probado",
                url=url,
                message="Marcadores provisionales visibles en el texto publicado",
                evidence=", ".join(sorted(set(parser.visible_markers))),
            )
        )

    # CNT-06: link hygiene
    if not kiosco and parser.http_external_links:
        audit.findings.append(
            Finding(
                rule_id="CNT-06",
                severity="P3",
                kind="mejora",
                url=url,
                message=f"Enlaces externos con http:// en lugar de https:// ({len(parser.http_external_links)})",
                evidence=", ".join(parser.http_external_links[:3]),
            )
        )

    if parser.blank_without_noopener:
        audit.findings.append(
            Finding(
                rule_id="CNT-06",
                severity="P3",
                kind="mejora",
                url=url,
                message=f"Enlaces target=\"_blank\" sin rel=\"noopener\" ({len(parser.blank_without_noopener)})",
                evidence=", ".join(parser.blank_without_noopener[:3]),
            )
        )

    return audit


def _sum_source_counts(counts: dict[str, Any], vertical: str, lang: str) -> int | None:
    """Extract total count for a vertical/lang from #nauscopio-source-counts."""
    if not isinstance(counts, dict):
        return None
    # Support nested structure { "audio": { "amplificadores": ... } } or flat keys
    target = counts.get(vertical) if isinstance(counts.get(vertical), dict) else counts
    if isinstance(target.get(lang), dict):
        target = target[lang]
    numeric_keys = ("amplificadores", "comparativas", "altavoces", "articulos", "herramientas")
    if all(isinstance(target.get(k), int) for k in numeric_keys):
        return sum(target[k] for k in numeric_keys)
    if isinstance(target.get("hasPartCount"), int):
        return target["hasPartCount"]
    if isinstance(target.get("total"), int):
        return target["total"]
    return None


def orphan_catalogs_missing(pages: list[PageAudit]) -> set[str]:
    """Require positive HTTP coverage of every configured index and front page."""
    checked = {slug_from_url(p.url) for p in pages if p.status_code == 200}
    return (set(INDEX_SPECS) | set(FRONT_PAGES)) - checked


def audit_cross_page(
    pages: list[PageAudit],
    sitemap_urls: list[str] | None = None,
    check_orphans: bool = True,
) -> tuple[list[Finding], list[dict[str, Any]]]:
    """Validate mirror hreflang reciprocity, broken/orphan internal links, and quadruple sync."""
    findings: list[Finding] = []
    sync_rows: list[dict[str, Any]] = []

    page_map: dict[str, PageAudit] = {normalize_url(p.url): p for p in pages}
    sitemap_set: set[str] = {_catalogue_key(u) for u in (sitemap_urls or [p.url for p in pages])}

    front_by_lang: dict[str, PageAudit] = {}
    for p in pages:
        slug = slug_from_url(p.url)
        if slug in FRONT_PAGES:
            front_by_lang[FRONT_PAGES[slug]] = p

    # 1. Mirror hreflang reciprocity (GOV-03, COD-07.C, CNT-05)
    # Resolve each target's return links only as far as the first match.
    # An invalid later href must not raise until a lookup reaches it.
    # Share the inventory keys: expanding short relative links under a long
    # path must not retain a separate copy of the full URL for every edge.
    inventory_urls = {url: url for url in page_map}
    returns: dict[str, tuple[set[str], Iterator[tuple[str, str]]]] = {}

    def links_back(target: PageAudit, source: str) -> bool:
        if target.url not in returns:
            returns[target.url] = set(), iter(target.hreflangs)
        seen, remaining = returns[target.url]
        if source in seen:
            return True
        for _, href in remaining:
            if not href:
                continue
            destination = inventory_urls.get(normalize_url(urljoin(target.url, href)))
            if destination is not None:
                seen.add(destination)
            if destination == source:
                return True
        return False

    for page in pages:
        if page.status_code != 200:
            continue
        norm_a = normalize_url(page.url)
        for hl, href in page.hreflangs:
            if not href:
                continue
            target_url = normalize_url(urljoin(page.url, href))
            if target_url == norm_a:
                continue
            target_page = page_map.get(target_url)
            if target_page is None:
                if check_orphans:
                    findings.append(
                        Finding(
                            rule_id="COD-07.C",
                            severity="P1",
                            kind="defecto probado",
                            url=page.url,
                            message=f"hreflang=\"{hl}\" apunta a URL ausente del inventario auditado",
                            evidence=target_url,
                        )
                    )
                continue
            if target_page.status_code == 0:
                continue  # La fase HTTP registra SIN ACCESO, no prueba un enlace roto.
            if target_page.status_code != 200:
                findings.append(
                    Finding(
                        rule_id="COD-07.C",
                        severity="P1",
                        kind="defecto probado",
                        url=page.url,
                        message=f"hreflang=\"{hl}\" apunta a espejo con HTTP {target_page.status_code}",
                        evidence=target_url,
                    )
                )
                continue
            if hl.lower() != "x-default":
                if not links_back(target_page, norm_a):
                    findings.append(
                        Finding(
                            rule_id="COD-07.C/CNT-05",
                            severity="P2",
                            kind="defecto probado",
                            url=page.url,
                            message=f"hreflang=\"{hl}\" no es recíproco desde {target_page.url}",
                            evidence=f"{page.url} -> {target_url} (sin vuelta)",
                        )
                    )

    # 2. Internal /p/*.html broken links & orphan pages (CNT-06)
    linked_from_catalog: set[str] = set()
    for page in pages:
        if page.status_code != 200:
            continue
        slug = slug_from_url(page.url)
        is_catalog = slug in INDEX_SPECS or slug in FRONT_PAGES
        for link in page.internal_p_links:
            if is_catalog:
                linked_from_catalog.add(link)
            if sitemap_urls is not None and sitemap_set and link not in sitemap_set:
                findings.append(
                    Finding(
                        rule_id="CNT-06",
                        severity="P1",
                        kind="defecto probado",
                        url=page.url,
                        message="Enlace interno /p/ no encontrado en sitemap-pages.xml",
                        evidence=link,
                    )
                )

    if check_orphans and sitemap_set and not orphan_catalogs_missing(pages):
        for s_url in sorted(sitemap_set):
            slug = slug_from_url(s_url)
            if slug in NON_ORPHAN_EXEMPT_SLUGS:
                continue
            if s_url not in linked_from_catalog:
                findings.append(
                    Finding(
                        rule_id="CNT-06",
                        severity="P2",
                        kind="defecto probado",
                        url=s_url,
                        message="Página editorial huérfana (sin enlace desde índices o portadas)",
                    )
                )

    # 3. Quadruple sync on canonical indexes (CNT-06)
    for page in pages:
        slug = slug_from_url(page.url)
        if slug not in INDEX_SPECS or page.status_code != 200:
            continue
        vertical, lang = INDEX_SPECS[slug]
        front_page = front_by_lang.get(lang)
        front_total = (
            _sum_source_counts(front_page.source_counts, vertical, lang)
            if front_page and front_page.source_counts
            else None
        )
        row = {
            "slug": slug,
            "vertical": vertical,
            "lang": lang,
            "cards": page.indice_cards,
            "pills_total": page.filter_pills_total,
            "has_part": page.has_part_count,
            "front_counts_sum": front_total if vertical == "audio" else None,
        }
        sync_rows.append(row)

        values = [v for v in (row["cards"], row["pills_total"], row["has_part"], row["front_counts_sum"]) if v is not None]
        if len(set(values)) > 1:
            findings.append(
                Finding(
                    rule_id="CNT-06",
                    severity="P2",
                    kind="defecto probado",
                    url=page.url,
                    message="Desincronización en contadores de índice/portada",
                    evidence=(
                        f"cards={row['cards']}, pills={row['pills_total']}, "
                        f"hasPart={row['has_part']}, front={row['front_counts_sum']}"
                    ),
                )
            )

    return findings, sync_rows


def fetch_url(url: str, timeout: int = 20) -> tuple[int, str, str, str]:
    """Fetch a URL via urllib and return (status_code, final_url, text, error)."""
    req = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.status, resp.geturl(), raw.decode(charset, errors="replace"), ""
    except HTTPError as exc:
        return exc.code, exc.geturl(), "", str(exc)
    except URLError as exc:
        return 0, url, "", str(exc.reason)
    except Exception as exc:  # pragma: no cover - defensive
        return 0, url, "", str(exc)


def fetch_asset(url: str, timeout: int = 20) -> tuple[int, str, bytes, str, str]:
    """Fetch raw bytes and declared MIME type; never decode before hashing."""
    req = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.geturl(), resp.read(), resp.headers.get_content_type(), ""
    except HTTPError as exc:
        return exc.code, exc.geturl(), b"", "", str(exc)
    except Exception as exc:
        return 0, url, b"", "", str(exc)


def check_robots(base_url: str, status: int, body: str, error: str) -> tuple[list[Finding], PhaseResult]:
    """Check declared Blogger directives, not the full effective crawler policy."""
    name = "Rastreo (robots.txt)"
    url = urljoin(base_url.rstrip("/") + "/", "robots.txt")
    if status in (0, 401, 403, 429):
        return [], PhaseResult(name, "SIN ACCESO", f"HTTP {status}: {error}")
    if status != 200:
        return [Finding("COD-07.C", "P1", "defecto probado", url,
                        f"robots.txt devuelve HTTP {status}")], PhaseResult(name, "FALLIDO", f"HTTP {status}")
    sitemaps: set[str] = set()
    agents: set[str] = set()
    rules_seen = False
    wildcard_blocks = False
    wildcard_allows_search = False
    for line in body.splitlines():
        key, sep, value = line.split("#", 1)[0].partition(":")
        if not sep:
            continue
        key, value = key.strip().lower(), value.strip()
        if key == "sitemap":
            sitemaps.add(value)
        elif key == "user-agent":
            if rules_seen:
                agents = set()
                rules_seen = False
            agents.add(value.lower())
        elif key in ("allow", "disallow"):
            rules_seen = True
            if "*" in agents:
                if key == "disallow" and value in ("/search", "/search*"):
                    wildcard_blocks = True
                if key == "allow" and value.startswith("/search"):
                    wildcard_allows_search = True
    expected = {urljoin(base_url.rstrip("/") + "/", name) for name in ("sitemap.xml", "sitemap-pages.xml")}
    missing = expected - sitemaps
    failures = []
    if missing:
        failures.append("Sitemap no declarado: " + ", ".join(sorted(missing)))
    if not wildcard_blocks or wildcard_allows_search:
        failures.append("No se acredita el bloqueo general /search en el grupo User-agent: *")
    detail = "HTTP 200; " + ("; ".join(failures) if failures else
                            "declaraciones Sitemap y Disallow /search presentes (no valida toda la política por bot).")
    findings = [Finding("COD-07.C", "P2", "defecto probado", url, message) for message in failures]
    return findings, PhaseResult(name, "FALLIDO" if findings else "VERIFICADO", detail)


def check_soft_404(
    base_url: str,
    probe_path: str = "/p/nauscopio-soft-404-probe-nonexistent.html",
    fetch_fn: Any = None,
    timeout: int = 20,
) -> tuple[list[Finding], PhaseResult]:
    """Verify that a nonexistent URL returns HTTP 404/410 instead of a soft 404."""
    probe_url = urljoin(base_url.rstrip("/") + "/", probe_path.lstrip("/"))
    st, final_u, body, err = (fetch_fn or fetch_url)(probe_url, timeout=timeout)
    if st in (404, 410):
        return [], PhaseResult("Sonda soft 404", "VERIFICADO", f"HTTP {st} en {probe_url}")
    if st in (0, 401, 403, 429) or is_rate_limited_response(st, final_u):
        return [], PhaseResult("Sonda soft 404", "SIN ACCESO", f"Error de red en {probe_url}: {err}")
    finding = Finding(
        rule_id="COD-07.B",
        severity="P1",
        kind="defecto probado",
        url=probe_url,
        message=f"Posible soft 404: URL inexistente devolvió HTTP {st} (destino: {final_u})",
        evidence=f"len={len(body)}",
    )
    return [finding], PhaseResult("Sonda soft 404", "FALLIDO", f"HTTP {st} inesperado en {probe_url}")


def verify_expected_sha(
    pages: list[PageAudit],
    expected_sha: str,
    asset_filter: str = "",
    fetch_fn: Any = None,
    timeout: int = 20,
    expected_digests: dict[str, str] | None = None,
    required_pages: list[str] | None = None,
) -> tuple[list[Finding], PhaseResult]:
    """Verify matching references, MIME and raw SHA-256; require only explicitly selected pages."""
    if not SHA40_RE.match(expected_sha):
        finding = Finding(
            rule_id="GOV-04/COD-08",
            severity="P1",
            kind="defecto probado",
            url="CLI --verify-sha",
            message=f"SHA esperado inválido (debe tener 40 hex): {expected_sha}",
        )
        return [finding], PhaseResult("Verificación SHA jsDelivr", "FALLIDO", "SHA esperado inválido.")

    findings: list[Finding] = []
    matched_urls: set[str] = set()
    matched_pages = 0
    matched_page_urls: set[str] = set()
    unavailable = False
    incomplete: list[str] = []
    expected_digests = expected_digests or {}
    required_urls = {normalize_url(u) for u in (required_pages or [])}
    page_map = {normalize_url(p.url): p for p in pages}

    for page in pages:
        if page.status_code != 200:
            continue
        page_matched = False
        for ref, asset_url in page.jsdelivr_refs:
            asset_path = urlparse(asset_url).path.partition(f"@{ref}/")[2]
            if asset_filter and asset_filter not in asset_path:
                continue
            matched_page_urls.add(normalize_url(page.url))
            if ref != expected_sha:
                findings.append(
                    Finding(
                        rule_id="GOV-04/COD-08",
                        severity="P1",
                        kind="defecto probado",
                        url=page.url,
                        message=f"SHA activo distinto al esperado ({expected_sha[:8]})",
                        evidence=f"{ref} ({asset_url})",
                    )
                )
            else:
                matched_urls.add(asset_url)
                page_matched = True
        if page_matched:
            matched_pages += 1

    for required in sorted(required_urls):
        page = page_map.get(required)
        if page is None:
            incomplete.append(f"Página exigida fuera de la muestra: {required}")
        elif page.status_code == 0:
            unavailable = True
            incomplete.append(f"Página exigida sin acceso: {required}")
        elif page.status_code != 200:
            incomplete.append(f"Página exigida sin HTML HTTP 200: {required}")
        elif required not in matched_page_urls:
            findings.append(Finding("GOV-04/COD-08", "P1", "defecto probado", required,
                                    f"No sirve el activo exigido (filtro: {asset_filter or 'todos'})"))
    if not matched_urls and not findings:
        incomplete.append("Ninguna referencia coincidente observada; sin cobertura positiva.")

    for asset_url in sorted(matched_urls):
        st, final_u, body, mime, err = (fetch_fn or fetch_asset)(asset_url, timeout=timeout)
        if st in (0, 401, 403, 429) or is_rate_limited_response(st, final_u):
            unavailable = True
            incomplete.append(f"Activo sin acceso HTTP {st}: {asset_url}")
            continue
        if st == 304:
            incomplete.append(f"HTTP 304 sin copia previa verificada: {asset_url}")
            continue
        if st != 200 or not body:
            findings.append(
                Finding(
                    rule_id="GOV-04/COD-08",
                    severity="P1",
                    kind="defecto probado",
                    url=asset_url,
                    message=f"Activo jsDelivr no disponible con HTTP 200 (HTTP {st})",
                    evidence=err or "cuerpo vacío",
                )
            )
            continue
        asset_path = urlparse(asset_url).path.partition(f"@{expected_sha}/")[2]
        suffix = Path(asset_path).suffix.lower()
        accepted = {
            ".css": {"text/css"},
            ".js": {"text/javascript", "application/javascript", "application/x-javascript"},
            ".mjs": {"text/javascript", "application/javascript", "application/x-javascript"},
            ".svg": {"image/svg+xml"},
        }.get(suffix)
        mime = mime.split(";", 1)[0].strip().lower()
        if accepted is None:
            incomplete.append(f"Tipo de activo sin política MIME: {asset_path}")
        elif mime not in accepted:
            findings.append(Finding("GOV-04/COD-08", "P1", "defecto probado", asset_url,
                                    f"Tipo de contenido inesperado: {mime or '(ausente)'}"))
        digest = expected_digests.get(asset_path)
        if not digest:
            incomplete.append(f"SHA-256 de referencia no aportado: {asset_path}")
        elif not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            incomplete.append(f"SHA-256 de referencia inválido: {asset_path}")
        else:
            actual = hashlib.sha256(body).hexdigest()
            if actual != digest.lower():
                findings.append(Finding("GOV-04/COD-08", "P1", "defecto probado", asset_url,
                                        "Bytes del activo no coinciden con SHA-256 esperado", actual))

    status = "FALLIDO" if findings else "SIN ACCESO" if unavailable else "NO EJECUTADO" if incomplete else "VERIFICADO"
    detail = (f"SHA {expected_sha[:8]}: {matched_pages}/{len(pages)} páginas con SHA coincidente, "
              f"{len(matched_urls)} referencias CDN; filtro sobre ruta: {asset_filter or '(sin filtro)'}; "
              f"{len(required_urls)} páginas expresamente exigidas. No comprueba referencias dinámicas.")
    if incomplete:
        detail += " Pendiente: " + "; ".join(incomplete)
    return findings, PhaseResult("Verificación SHA jsDelivr", status, detail)


def parse_sitemap_urls(xml_text: str) -> list[str]:
    """Extract <loc> URLs from a Blogger XML sitemap."""
    root = ET.fromstring(xml_text)
    urls: list[str] = []
    for elem in root.iter():
        if elem.tag.endswith("loc") and elem.text:
            urls.append(elem.text.strip())
    return urls


CWV_INIT_SCRIPT = """
window.__nauscopioCWV = { lcp: null, cls: 0 };
try {
  new PerformanceObserver((list) => {
    const entries = list.getEntries();
    if (entries.length) {
      window.__nauscopioCWV.lcp = entries[entries.length - 1].startTime;
    }
  }).observe({ type: 'largest-contentful-paint', buffered: true });
} catch (e) {}
try {
  new PerformanceObserver((list) => {
    for (const entry of list.getEntries()) {
      if (!entry.hadRecentInput) {
        window.__nauscopioCWV.cls += entry.value;
      }
    }
  }).observe({ type: 'layout-shift', buffered: true });
} catch (e) {}
"""


def is_rate_limited_response(status: int, url: str) -> bool:
    """Detect Google/Blogger rate-limit or sorry-page challenges (HTTP 429)."""
    return status == 429 or "google.com/sorry" in url.lower()


def run_browser_checks(
    pages: list[PageAudit],
    timeout_ms: int = 20000,
    delay_sec: float = 1.2,
) -> PhaseResult:
    """Optionally run Playwright Desktop (1280x900) and Mobile (375x812) checks + lab CWV."""
    if importlib.util.find_spec("playwright") is None:
        return PhaseResult(
            phase="Navegador (Playwright 1280x900 / 375x812)",
            status="SIN ACCESO",
            detail="Playwright no está instalado en este entorno Python.",
        )

    from playwright.sync_api import sync_playwright  # type: ignore

    console_errors_total = 0
    failed_requests_total = 0
    mobile_overflows = 0
    rate_limited_pages = 0
    error_pages = 0
    lcp_values: list[float] = []
    cls_values: list[float] = []
    checked = 0

    def _safe_close(resource: Any) -> None:
        if resource is not None:
            try:
                resource.close()
            except Exception:
                pass

    def _emit_observed_errors(
        page_audit: PageAudit, console_errs: list[str], failed_reqs: list[str]
    ) -> None:
        nonlocal console_errors_total, failed_requests_total
        console_errors_total += len(console_errs)
        failed_requests_total += len(failed_reqs)
        if console_errs:
            page_audit.findings.append(
                Finding(
                    rule_id="COD-08",
                    severity="P1",
                    kind="defecto probado",
                    url=page_audit.url,
                    message=f"Errores de consola JS en navegador ({len(console_errs)})",
                    evidence="; ".join(console_errs[:3]),
                )
            )
        if failed_reqs:
            page_audit.findings.append(
                Finding(
                    rule_id="COD-08",
                    severity="P1",
                    kind="defecto probado",
                    url=page_audit.url,
                    message=f"Peticiones fallidas >=400 en navegador ({len(failed_reqs)})",
                    evidence="; ".join(failed_reqs[:3]),
                )
            )

    def _is_main_document_response(res: Any, norm_page_url: str) -> bool:
        req = getattr(res, "request", None)
        if req is not None:
            frame = getattr(req, "frame", None)
            if frame is not None and getattr(frame, "parent_frame", None) is not None:
                return False
            req_type = getattr(req, "resource_type", None)
            is_nav_fn = getattr(req, "is_navigation_request", None)
            is_nav = bool(is_nav_fn()) if callable(is_nav_fn) else False
            if req_type is not None or callable(is_nav_fn):
                return req_type == "document" or is_nav
        return normalize_url(res.url) == norm_page_url

    def _run_viewport(
        ctx: Any, url: str, norm_page_url: str, *, capture_metrics: bool
    ) -> dict[str, Any]:
        console_errs: list[str] = []
        failed_reqs: list[str] = []
        main_doc_rate_limited = False
        subresource_rate_limited = False
        metrics: dict[str, Any] | None = None
        exc: Exception | None = None
        pg = None
        try:
            pg = ctx.new_page()

            def _on_console(msg: Any, buf: list[str] = console_errs) -> None:
                if msg.type == "error" and "429" not in msg.text:
                    buf.append(msg.text)

            def _on_response(res: Any, buf: list[str] = failed_reqs) -> None:
                nonlocal main_doc_rate_limited, subresource_rate_limited
                if is_rate_limited_response(res.status, res.url):
                    if _is_main_document_response(res, norm_page_url):
                        main_doc_rate_limited = True
                    else:
                        subresource_rate_limited = True
                elif res.status >= 400:
                    buf.append(f"{res.status} {res.url}")

            pg.on("console", _on_console)
            pg.on("response", _on_response)
            nav_res = pg.goto(url, wait_until="load", timeout=timeout_ms)
            if nav_res is not None and is_rate_limited_response(nav_res.status, nav_res.url):
                main_doc_rate_limited = True
            pg.wait_for_timeout(400)
            if capture_metrics and not main_doc_rate_limited:
                metrics = pg.evaluate(
                    """() => ({
                        overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
                        hasMnav: !!document.querySelector('#mnav-auto'),
                        lcp: window.__nauscopioCWV ? window.__nauscopioCWV.lcp : null,
                        cls: window.__nauscopioCWV ? window.__nauscopioCWV.cls : 0
                    })"""
                )
        except Exception as err:
            exc = err
        finally:
            _safe_close(pg)
        return {
            "console_errs": console_errs,
            "failed_reqs": failed_reqs,
            "main_doc_rate_limited": main_doc_rate_limited,
            "subresource_rate_limited": subresource_rate_limited,
            "metrics": metrics,
            "exc": exc,
        }

    try:
        with sync_playwright() as p:
            browser = None
            ctx_desk = None
            ctx_mob = None
            try:
                browser = p.chromium.launch(channel="msedge", headless=True, chromium_sandbox=True)
                ctx_desk = browser.new_context(viewport={"width": 1280, "height": 900})
                ctx_mob = browser.new_context(viewport={"width": 375, "height": 812})
                ctx_mob.add_init_script(CWV_INIT_SCRIPT)
                ok_pages = [pa for pa in pages if pa.status_code == 200]
                total = len(ok_pages)
                for idx, page_audit in enumerate(ok_pages, start=1):
                    norm_page_url = normalize_url(page_audit.url)
                    desk = _run_viewport(ctx_desk, page_audit.url, norm_page_url, capture_metrics=False)
                    mob = _run_viewport(ctx_mob, page_audit.url, norm_page_url, capture_metrics=True)

                    valid_console: list[str] = []
                    valid_failed: list[str] = []
                    instrumental_excs: list[Exception] = []
                    any_doc_rl = desk["main_doc_rate_limited"] or mob["main_doc_rate_limited"]
                    any_sub_rl = False

                    for win in (desk, mob):
                        if win["main_doc_rate_limited"]:
                            continue
                        valid_console.extend(win["console_errs"])
                        valid_failed.extend(win["failed_reqs"])
                        if win["subresource_rate_limited"]:
                            any_sub_rl = True
                        if win["exc"] is not None:
                            instrumental_excs.append(win["exc"])

                    mob_valid_metrics = (
                        not mob["main_doc_rate_limited"] and mob["exc"] is None and mob["metrics"] is not None
                    )
                    if any_doc_rl and not valid_console and not valid_failed and not mob_valid_metrics:
                        rate_limited_pages += 1
                        page_audit.browser = {"rate_limited": True}
                        if delay_sec > 0 and idx < total:
                            time.sleep(delay_sec)
                        continue

                    _emit_observed_errors(page_audit, valid_console, valid_failed)

                    if instrumental_excs:
                        error_pages += 1
                        first_err = str(instrumental_excs[0])[:200]
                        page_audit.findings.append(
                            Finding(
                                rule_id="COD-08",
                                severity="P2",
                                kind="pendiente",
                                url=page_audit.url,
                                message="Comprobación de navegador incompleta (error instrumental Playwright)",
                                evidence=first_err,
                            )
                        )

                    if any_doc_rl or any_sub_rl:
                        rate_limited_pages += 1

                    if mob_valid_metrics:
                        checked += 1
                        metrics = mob["metrics"]
                        overflow = bool(metrics.get("overflow"))
                        has_mnav = bool(metrics.get("hasMnav"))
                        lcp_ms = round(float(metrics["lcp"]), 1) if metrics.get("lcp") is not None else None
                        cls_val = round(float(metrics.get("cls") or 0.0), 4)

                        if lcp_ms is not None:
                            lcp_values.append(lcp_ms)
                        cls_values.append(cls_val)

                        if overflow:
                            mobile_overflows += 1
                            page_audit.findings.append(
                                Finding(
                                    rule_id="COD-08",
                                    severity="P2",
                                    kind="defecto probado",
                                    url=page_audit.url,
                                    message="Desbordamiento horizontal en móvil (375x812)",
                                )
                            )
                        if cls_val > 0.1:
                            page_audit.findings.append(
                                Finding(
                                    rule_id="COD-08",
                                    severity="P2",
                                    kind="riesgo",
                                    url=page_audit.url,
                                    message=f"CLS de laboratorio en móvil > 0.1 ({cls_val})",
                                )
                            )
                        if lcp_ms is not None and lcp_ms > 2500:
                            page_audit.findings.append(
                                Finding(
                                    rule_id="COD-08",
                                    severity="P3",
                                    kind="mejora",
                                    url=page_audit.url,
                                    message=f"LCP de laboratorio en móvil > 2500 ms ({lcp_ms} ms)",
                                )
                            )
                        page_audit.browser = {
                            "console_errors": len(valid_console),
                            "failed_requests": len(valid_failed),
                            "mobile_overflow": overflow,
                            "has_mnav_auto": has_mnav,
                            "mobile_lcp_ms": lcp_ms,
                            "mobile_cls": cls_val,
                            **({"partial_rate_limited": True} if any_doc_rl else {}),
                            **({"subresource_rate_limited": True} if any_sub_rl else {}),
                            **({"error": str(instrumental_excs[0])[:200]} if instrumental_excs else {}),
                        }
                    else:
                        page_audit.browser = {
                            "console_errors": len(valid_console),
                            "failed_requests": len(valid_failed),
                            **({"partial_rate_limited": True} if any_doc_rl else {}),
                            **({"subresource_rate_limited": True} if any_sub_rl else {}),
                            **({"error": str(instrumental_excs[0])[:200]} if instrumental_excs else {}),
                        }

                    if idx % 10 == 0 or idx == total:
                        print(f"[browser] {idx}/{total} páginas comprobadas", file=sys.stderr)
                    if delay_sec > 0 and idx < total:
                        time.sleep(delay_sec)
            finally:
                _safe_close(ctx_desk)
                _safe_close(ctx_mob)
                _safe_close(browser)
    except Exception as exc:
        return PhaseResult(
            phase="Navegador (Playwright 1280x900 / 375x812)",
            status="SIN ACCESO",
            detail=f"Error de infraestructura Playwright: {str(exc)[:200]}",
        )

    lcp_max = f"{max(lcp_values):.0f} ms" if lcp_values else "ND"
    cls_max = f"{max(cls_values):.4f}" if cls_values else "ND"
    phase_status = "SIN ACCESO" if (rate_limited_pages > 0 or error_pages > 0) else "VERIFICADO"
    return PhaseResult(
        phase="Navegador (Playwright 1280x900 / 375x812)",
        status=phase_status,
        detail=(
            f"Páginas={checked}, rate_limited={rate_limited_pages}, errores_instrumentales={error_pages}, "
            f"errores_consola={console_errors_total}, peticiones_fallidas={failed_requests_total}, "
            f"overflows_movil={mobile_overflows}, LCP_max_lab={lcp_max}, CLS_max_lab={cls_max}"
        ),
    )


def compute_verdict(findings: list[Finding], phases: list[PhaseResult]) -> str:
    """GOV-07 verdict for the evaluated scope; missing evidence is not a defect."""
    has_blocker = any(f.kind == "defecto probado" and f.severity in ("P0", "P1") for f in findings)
    if has_blocker or any(p.required and p.status in ("FALLIDO", "SIN ACCESO", "NO EJECUTADO") for p in phases):
        return "NO APTO"

    if findings or any(p.status in ("FALLIDO", "SIN ACCESO", "NO EJECUTADO") for p in phases):
        return "APTO CON RESERVAS"

    return "APTO"


def compute_exit_code(findings: list[Finding], phases: list[PhaseResult]) -> int:
    """1: observed defect; 2: essential check incomplete; 0: neither (not a universal PASS)."""
    if any(f.kind == "defecto probado" for f in findings) or any(p.status == "FALLIDO" for p in phases):
        return 1
    if any(p.required and p.status in ("SIN ACCESO", "NO EJECUTADO") for p in phases):
        return 2
    return 0


def render_markdown_report(
    pages: list[PageAudit],
    cross_findings: list[Finding],
    sync_rows: list[dict[str, Any]],
    phases: list[PhaseResult],
    timestamp: str,
) -> str:
    """Render a V11.2.1-compliant Markdown audit report."""
    all_findings = [f for p in pages for f in p.findings] + cross_findings
    verdict = compute_verdict(all_findings, phases)

    counts = {sev: sum(1 for f in all_findings if f.severity == sev) for sev in ("P0", "P1", "P2", "P3")}
    lines: list[str] = [
        f"# Auditoría Técnica y de Catálogo — Nauscopio ({timestamp})",
        "",
        f"**Dictamen formal (`GOV-07`):** **`{verdict}`**",
        f"- **URLs analizadas:** {len(pages)}",
        f"- **Hallazgos:** P0={counts['P0']} · P1={counts['P1']} · P2={counts['P2']} · P3={counts['P3']}",
        "",
        "## 1. Registro de fases y capacidades (`GOV-05`)",
        "",
        "| Fase / Herramienta | Esencial | Estado | Detalle |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for ph in phases:
        lines.append(f"| {ph.phase} | {'Sí' if ph.required else 'No'} | `{ph.status}` | {ph.detail} |")

    lines.extend(["", "## 2. Hallazgos por severidad (`P0`–`P3`)", ""])
    if not all_findings:
        lines.append("Sin hallazgos en las fases ejecutadas.")
    else:
        for sev in ("P0", "P1", "P2", "P3"):
            sev_items = [f for f in all_findings if f.severity == sev]
            if not sev_items:
                continue
            lines.append(f"### {sev} ({len(sev_items)})")
            for f in sev_items:
                ev = f" — Evidencia: `{f.evidence}`" if f.evidence else ""
                lines.append(f"- **[{f.rule_id}]** ({f.kind}) {f.url}: {f.message}{ev}")
            lines.append("")

    if sync_rows:
        lines.extend(
            [
                "## 3. Sincronización de índices y portadas (`CNT-06`)",
                "",
                "| Índice | Vertical | Idioma | Tarjetas | Píldoras | `hasPart` | Portada |",
                "| :--- | :--- | :--- | ---: | ---: | ---: | ---: |",
            ]
        )
        for r in sync_rows:
            lines.append(
                f"| `{r['slug']}` | {r['vertical']} | `{r['lang']}` | "
                f"{r['cards']} | {r['pills_total'] if r['pills_total'] is not None else 'ND'} | "
                f"{r['has_part'] if r['has_part'] is not None else 'ND'} | "
                f"{r['front_counts_sum'] if r['front_counts_sum'] is not None else 'N/A'} |"
            )
        lines.append("")

    lines.extend(
        [
            "## 4. Matriz resumida por URL (`COD-07.A`)",
            "",
            "| URL | HTTP | `html` / `p52` | Canonical OK | `hreflang` | JSON-LD |",
            "| :--- | ---: | :--- | :--- | ---: | ---: |",
        ]
    )
    for p in pages:
        canon_ok = "Sí" if (p.canonical and normalize_url(p.canonical) == normalize_url(p.url)) else "No"
        langs = f"{p.html_lang or '-'} / {p.p52_lang or '-'}"
        lines.append(
            f"| {p.url} | {p.status_code} | `{langs}` | {canon_ok} | {len(p.hreflangs)} | {p.json_ld_count} |"
        )

    browser_pages = [p for p in pages if p.browser]
    if browser_pages:
        lines.extend(
            [
                "",
                "## 5. Renderizado, móvil y CWV de laboratorio (`--browser`)",
                "",
                "> Nota: LCP y CLS medidos con Playwright en entorno local (datos de laboratorio, no datos reales CrUX de GSC).",
                "",
                "| URL | Consola | Req >=400 | Overflow móvil | `#mnav-auto` | LCP lab (ms) | CLS lab |",
                "| :--- | ---: | ---: | :--- | :--- | ---: | ---: |",
            ]
        )
        for p in browser_pages:
            b = p.browser
            if b.get("rate_limited"):
                lines.append(f"| {p.url} | 429 | 429 | - | - | - | - |")
                continue
            has_valid_data = (
                "mobile_overflow" in b
                or bool(b.get("console_errors"))
                or bool(b.get("failed_requests"))
            )
            if "error" in b and not has_valid_data:
                lines.append(f"| {p.url} | ERR | ERR | - | - | - | - |")
                continue
            tags = []
            if b.get("partial_rate_limited") or b.get("subresource_rate_limited"):
                tags.append("429 parcial")
            if "error" in b:
                tags.append("ERR parcial")
            url_cell = f"{p.url} ({', '.join(tags)})" if tags else p.url
            console_str = str(b["console_errors"]) if "console_errors" in b else "ND"
            failed_str = str(b["failed_requests"]) if "failed_requests" in b else "ND"
            ov = ("Sí" if b["mobile_overflow"] else "No") if "mobile_overflow" in b else "ND"
            mnav = ("Sí" if b["has_mnav_auto"] else "No") if "has_mnav_auto" in b else "ND"
            lcp = b.get("mobile_lcp_ms")
            lcp_str = f"{lcp:.0f}" if isinstance(lcp, (int, float)) else "ND"
            cls = b.get("mobile_cls")
            cls_str = f"{cls:.4f}" if isinstance(cls, (int, float)) else "ND"
            lines.append(
                f"| {url_cell} | {console_str} | {failed_str} | "
                f"{ov} | {mnav} | {lcp_str} | {cls_str} |"
            )

    lines.extend(["", f"**Cierre (`GOV-07`):** Dictamen final **`{verdict}`**."])
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Auditor técnico, SEO y de catálogos para Nauscopio (V11.2.3). Salidas: 0 sin defectos comprobados ni prueba esencial pendiente; 1 defecto; 2 prueba esencial incompleta."
    )
    parser.add_argument("--sitemap", default=DEFAULT_SITEMAP, help="URL de sitemap-pages.xml")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="URL base del sitio")
    parser.add_argument("--url", action="append", help="Auditar URL concreta (repetible)")
    parser.add_argument("--limit", type=int, default=None, help="Límite máximo de URLs del sitemap")
    parser.add_argument("--workers", type=int, default=6, help="Hilos HTTP concurrentes")
    parser.add_argument("--timeout", type=int, default=20, help="Timeout por petición (s)")
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Ejecutar validación en navegador real con Playwright (1280x900 y 375x812)",
    )
    parser.add_argument(
        "--browser-delay",
        type=float,
        default=1.2,
        help="Pausa en segundos entre páginas en modo --browser para evitar HTTP 429",
    )
    parser.add_argument(
        "--verify-sha",
        default=None,
        help="Verificar referencias HTML al commit SHA de 40 caracteres, MIME y bytes del CDN mediante --verify-digest",
    )
    parser.add_argument(
        "--verify-asset",
        default="",
        help="Subcadena de la ruta del activo (p. ej. report-core.min.css); sin filtro comprueba todas las referencias HTML",
    )
    parser.add_argument("--verify-digest", action="append", default=[], metavar="RUTA=SHA256",
                        help="Huella SHA-256 esperada por ruta relativa del activo (repetible); sin huella, prueba incompleta")
    parser.add_argument("--verify-page", action="append", default=[], metavar="URL",
                        help="URL de la muestra que debe referenciar el activo filtrado (repetible)")
    parser.add_argument(
        "--soft-404-path",
        default="/p/nauscopio-soft-404-probe-nonexistent.html",
        help="Ruta inexistente para la sonda de soft 404",
    )
    parser.add_argument(
        "--skip-soft-404",
        action="store_true",
        help="Omitir la sonda HTTP de soft 404",
    )
    parser.add_argument("--out", help="Ruta de salida para el informe Markdown")
    parser.add_argument("--json-out", help="Ruta de salida para el informe JSON")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit debe ser positivo")
    if (args.verify_digest or args.verify_page) and not args.verify_sha:
        parser.error("--verify-digest y --verify-page requieren --verify-sha")
    digests = {}
    for spec in args.verify_digest:
        path, sep, digest = spec.partition("=")
        if not sep or not path or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            parser.error("--verify-digest requiere RUTA=SHA256 (64 hex)")
        if path in digests and digests[path] != digest.lower():
            parser.error("Huellas contradictorias para una misma ruta")
        digests[path] = digest.lower()
    args.verify_digest = digests
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    phases: list[PhaseResult] = []
    sitemap_urls: list[str] | None = None

    if args.url:
        target_urls = args.url
        is_full_run = False
        phases.append(
            PhaseResult("Descubrimiento (sitemap)", "NO APLICABLE", "Ejecución acotada por --url.")
        )
    else:
        st, final_u, xml_body, err = fetch_url(args.sitemap, timeout=args.timeout)
        unavailable = st in (0, 401, 403, 429) or is_rate_limited_response(st, final_u)
        parse_error = ""
        if st == 200 and not unavailable:
            try:
                sitemap_urls = parse_sitemap_urls(xml_body)
                if not sitemap_urls:
                    parse_error = "Sitemap sin URLs"
            except ET.ParseError as exc:
                parse_error = f"XML inválido: {exc}"
        if st != 200 or unavailable or parse_error:
            phases.append(
                PhaseResult("Descubrimiento (sitemap)", "SIN ACCESO" if unavailable else "FALLIDO",
                            f"HTTP {st} al leer {args.sitemap}: {err or parse_error}")
            )
            return _finish_report(args, [], [], [], phases, now_iso)
        target_urls = sitemap_urls[: args.limit] if args.limit else sitemap_urls
        is_full_run = args.limit is None
        phases.append(
            PhaseResult(
                "Descubrimiento (sitemap)",
                "VERIFICADO",
                f"{len(sitemap_urls)} URLs en sitemap; auditadas {len(target_urls)}.",
            )
        )

    # Fetch robots.txt
    robots_url = urljoin(args.base_url.rstrip("/") + "/", "robots.txt")
    r_st, r_final, r_txt, r_err = fetch_url(robots_url, timeout=args.timeout)
    if is_rate_limited_response(r_st, r_final):
        r_st = 429
    extra_findings, robots_phase = check_robots(args.base_url, r_st, r_txt, r_err)
    phases.append(robots_phase)
    if not args.skip_soft_404:
        soft_findings, soft_phase = check_soft_404(
            args.base_url,
            probe_path=args.soft_404_path,
            timeout=args.timeout,
        )
        phases.append(soft_phase)
        extra_findings.extend(soft_findings)

    # Fetch and analyze pages concurrently
    pages: list[PageAudit] = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        future_map = {pool.submit(fetch_url, u, args.timeout): u for u in target_urls}
        for fut in as_completed(future_map):
            # Each completed future owns its HTTP response until released.
            u = future_map.pop(fut)
            st, final_u, body, err = fut.result()
            if st in (0, 401, 403, 429) or is_rate_limited_response(st, final_u):
                pa = PageAudit(url=u, final_url=final_u, status_code=0, error=err)
                pa.error = f"HTTP {st}: {err or 'acceso no disponible'}"
            else:
                pa = analyze_page_html(u, body, status_code=st, final_url=final_u)
            pages.append(pa)
            del fut, body

    pages.sort(key=lambda p: p.url)
    unavailable_count = sum(p.status_code == 0 for p in pages)
    failed_count = sum(p.status_code not in (0, 200) for p in pages)
    phases.append(PhaseResult("Auditoría HTTP + HTML fuente/SEO",
                              "FALLIDO" if failed_count else "SIN ACCESO" if unavailable_count else "VERIFICADO",
                              f"{len(pages)} páginas procesadas; HTTP fallido={failed_count}; sin acceso={unavailable_count}."))

    if is_full_run:
        missing_catalogs = orphan_catalogs_missing(pages)
        phases.append(PhaseResult(
            "Cobertura de índices/portadas para huérfanas",
            "NO EJECUTADO" if missing_catalogs else "VERIFICADO",
            "Faltan índices/portadas HTTP 200: " + ", ".join(sorted(missing_catalogs))
            if missing_catalogs else "Todos los índices/portadas configurados con HTTP 200."
        ))
    cross_findings, sync_rows = audit_cross_page(pages, sitemap_urls=sitemap_urls, check_orphans=is_full_run)
    cross_findings = extra_findings + cross_findings

    if args.verify_sha:
        sha_findings, sha_phase = verify_expected_sha(
            pages,
            args.verify_sha,
            asset_filter=args.verify_asset,
            timeout=args.timeout,
            expected_digests=args.verify_digest,
            required_pages=args.verify_page,
        )
        phases.append(sha_phase)
        cross_findings.extend(sha_findings)

    if args.browser:
        phases.append(
            run_browser_checks(
                pages,
                timeout_ms=args.timeout * 1000,
                delay_sec=args.browser_delay,
            )
        )
    else:
        phases.append(
            PhaseResult(
                "Navegador (Playwright 1280x900 / 375x812)",
                "NO EJECUTADO",
                "Ejecutar con --browser para validar DOM renderizado y consola.",
                required=False,
            )
        )

    return _finish_report(args, pages, cross_findings, sync_rows, phases, now_iso)


def _finish_report(args: argparse.Namespace, pages: list[PageAudit], cross_findings: list[Finding],
                   sync_rows: list[dict[str, Any]], phases: list[PhaseResult], now_iso: str) -> int:
    report = render_markdown_report(pages, cross_findings, sync_rows, phases, now_iso)
    all_findings = [f for p in pages for f in p.findings] + cross_findings

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")

    if args.json_out:
        payload = {
            "timestamp": now_iso,
            "verdict": compute_verdict(all_findings, phases),
            "phases": [asdict(ph) for ph in phases],
            "sync_rows": sync_rows,
            "cross_findings": [asdict(f) for f in cross_findings],
            "pages": [asdict(p) for p in pages],
        }
        j_path = Path(args.json_out)
        j_path.parent.mkdir(parents=True, exist_ok=True)
        j_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    if not args.out:
        print(report)
    else:
        print(f"Informe escrito en {args.out}")
    return compute_exit_code(all_findings, phases)


if __name__ == "__main__":
    sys.exit(main())
