#!/usr/bin/env python3
"""Automated technical, SEO, mirror, and catalog auditor for Nauscopio (V11.2.3).

Zero-dependency core using Python 3.12 standard library, with optional
Playwright support (`--browser`) for Desktop (1280x900) and Mobile (375x812)
DOM/console checks.
"""

from __future__ import annotations

import argparse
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
from typing import Any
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


class PageParser(HTMLParser):
    """Single-pass HTML parser extracting Nauscopio DOM, SEO, and catalog signals."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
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

        self._tag_stack: list[str] = []
        self._p52_depth: int = 0
        self._filter_pills_depth: int = 0
        self._in_json_ld: bool = False
        self._json_ld_buf: list[str] = []
        self._in_source_counts: bool = False
        self._source_counts_buf: list[str] = []
        self._in_h3: bool = False
        self._h3_buf: list[str] = []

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
        self._tag_stack.append(t)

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
                parsed = urlparse(href)
                if parsed.path.startswith("/p/") or (
                    parsed.netloc.lower() == "nauscopio.blogspot.com"
                    and parsed.path.startswith("/p/")
                ):
                    self.internal_p_links.append(href)
                if parsed.scheme in ("http", "https") and parsed.netloc.lower() not in (
                    "",
                    "nauscopio.blogspot.com",
                ):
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
        if self._tag_stack:
            self._tag_stack.pop()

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

        ignored_tags = {"script", "style", "code", "pre"}
        if not any(tag in ignored_tags for tag in self._tag_stack):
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
                if ISO_DATE_ONLY_RE.match(val_s) or ISO_DATETIME_TZ_RE.match(val_s):
                    continue
                if "T" in val_s:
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
    parser = PageParser()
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
        normalize_url(urljoin(audit.final_url, link)) for link in parser.internal_p_links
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


def audit_cross_page(
    pages: list[PageAudit],
    sitemap_urls: list[str] | None = None,
    check_orphans: bool = True,
) -> tuple[list[Finding], list[dict[str, Any]]]:
    """Validate mirror hreflang reciprocity, broken/orphan internal links, and quadruple sync."""
    findings: list[Finding] = []
    sync_rows: list[dict[str, Any]] = []

    page_map: dict[str, PageAudit] = {normalize_url(p.url): p for p in pages}
    sitemap_set: set[str] = {normalize_url(u) for u in (sitemap_urls or [p.url for p in pages])}

    front_by_lang: dict[str, PageAudit] = {}
    for p in pages:
        slug = slug_from_url(p.url)
        if slug in FRONT_PAGES:
            front_by_lang[FRONT_PAGES[slug]] = p

    # 1. Mirror hreflang reciprocity (GOV-03, COD-07.C, CNT-05)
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
                reciprocal = any(
                    normalize_url(urljoin(target_page.url, t_href)) == norm_a
                    for _, t_href in target_page.hreflangs
                    if t_href
                )
                if not reciprocal:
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
            if sitemap_set and link not in sitemap_set:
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

    if check_orphans and sitemap_set:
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


def check_soft_404(
    base_url: str,
    probe_path: str = "/p/nauscopio-soft-404-probe-nonexistent.html",
    fetch_fn: Any = fetch_url,
    timeout: int = 20,
) -> tuple[list[Finding], PhaseResult]:
    """Verify that a nonexistent URL returns HTTP 404/410 instead of a soft 404."""
    probe_url = urljoin(base_url.rstrip("/") + "/", probe_path.lstrip("/"))
    st, final_u, body, err = fetch_fn(probe_url, timeout=timeout)
    if st in (404, 410):
        return [], PhaseResult("Sonda soft 404", "VERIFICADO", f"HTTP {st} en {probe_url}")
    if st == 0:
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
    fetch_fn: Any = fetch_url,
    timeout: int = 20,
) -> tuple[list[Finding], PhaseResult]:
    """Verify audited pages serve the expected 40-char jsDelivr SHA and CDN returns HTTP 200."""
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

    for page in pages:
        page_matched = False
        for ref, asset_url in page.jsdelivr_refs:
            if asset_filter and asset_filter not in asset_url:
                continue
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

    if not matched_urls and not findings:
        suffix = f" para '{asset_filter}'" if asset_filter else ""
        findings.append(
            Finding(
                rule_id="GOV-04/COD-08",
                severity="P1",
                kind="defecto probado",
                url="sitio",
                message=f"Ninguna página auditada sirve el SHA esperado {expected_sha}{suffix}",
            )
        )

    for asset_url in sorted(matched_urls):
        st, _, body, err = fetch_fn(asset_url, timeout=timeout)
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

    status = "VERIFICADO" if not findings else "FALLIDO"
    detail = f"SHA {expected_sha[:8]}: {matched_pages} páginas coincidentes, {len(matched_urls)} activos CDN comprobados."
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
    lcp_values: list[float] = []
    cls_values: list[float] = []
    checked = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx_desk = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx_mob = browser.new_context(viewport={"width": 375, "height": 812})
        ctx_mob.add_init_script(CWV_INIT_SCRIPT)
        try:
            ok_pages = [pa for pa in pages if pa.status_code == 200]
            total = len(ok_pages)
            for idx, page_audit in enumerate(ok_pages, start=1):
                console_errs: list[str] = []
                failed_reqs: list[str] = []
                rate_limited = False
                page = None
                mpage = None
                try:
                    page = ctx_desk.new_page()

                    def _on_console(msg: Any, buf: list[str] = console_errs) -> None:
                        if msg.type == "error" and "429" not in msg.text:
                            buf.append(msg.text)

                    def _on_response(res: Any, buf: list[str] = failed_reqs) -> None:
                        nonlocal rate_limited
                        if is_rate_limited_response(res.status, res.url):
                            rate_limited = True
                        elif res.status >= 400:
                            buf.append(f"{res.status} {res.url}")

                    page.on("console", _on_console)
                    page.on("response", _on_response)
                    page.goto(page_audit.url, wait_until="load", timeout=timeout_ms)
                    page.wait_for_timeout(400)

                    mpage = ctx_mob.new_page()
                    mpage.on("response", _on_response)
                    mpage.goto(page_audit.url, wait_until="load", timeout=timeout_ms)
                    mpage.wait_for_timeout(400)
                    metrics = mpage.evaluate(
                        """() => ({
                            overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
                            hasMnav: !!document.querySelector('#mnav-auto'),
                            lcp: window.__nauscopioCWV ? window.__nauscopioCWV.lcp : null,
                            cls: window.__nauscopioCWV ? window.__nauscopioCWV.cls : 0
                        })"""
                    )
                except Exception as exc:
                    page_audit.findings.append(
                        Finding(
                            rule_id="COD-08",
                            severity="P1",
                            kind="defecto probado",
                            url=page_audit.url,
                            message="Error al cargar página en navegador Playwright",
                            evidence=str(exc)[:200],
                        )
                    )
                    page_audit.browser = {"error": str(exc)[:200]}
                    continue
                finally:
                    if page is not None:
                        page.close()
                    if mpage is not None:
                        mpage.close()

                checked += 1
                overflow = bool(metrics.get("overflow"))
                has_mnav = bool(metrics.get("hasMnav"))
                lcp_ms = round(float(metrics["lcp"]), 1) if metrics.get("lcp") is not None else None
                cls_val = round(float(metrics.get("cls") or 0.0), 4)

                console_errors_total += len(console_errs)
                failed_requests_total += len(failed_reqs)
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

                if rate_limited:
                    rate_limited_pages += 1
                    page_audit.browser = {"rate_limited": True}
                    if delay_sec > 0 and idx < total:
                        time.sleep(delay_sec)
                    continue

                page_audit.browser = {
                    "console_errors": len(console_errs),
                    "failed_requests": len(failed_reqs),
                    "mobile_overflow": overflow,
                    "has_mnav_auto": has_mnav,
                    "mobile_lcp_ms": lcp_ms,
                    "mobile_cls": cls_val,
                }
                if idx % 10 == 0 or idx == total:
                    print(f"[browser] {idx}/{total} páginas comprobadas", file=sys.stderr)
                if delay_sec > 0 and idx < total:
                    time.sleep(delay_sec)
        finally:
            ctx_desk.close()
            ctx_mob.close()
            browser.close()

    lcp_max = f"{max(lcp_values):.0f} ms" if lcp_values else "ND"
    cls_max = f"{max(cls_values):.4f}" if cls_values else "ND"
    phase_status = "SIN ACCESO" if rate_limited_pages > 0 else "VERIFICADO"
    return PhaseResult(
        phase="Navegador (Playwright 1280x900 / 375x812)",
        status=phase_status,
        detail=(
            f"Páginas={checked}, rate_limited={rate_limited_pages}, errores_consola={console_errors_total}, "
            f"peticiones_fallidas={failed_requests_total}, overflows_movil={mobile_overflows}, "
            f"LCP_max_lab={lcp_max}, CLS_max_lab={cls_max}"
        ),
    )


def compute_verdict(findings: list[Finding], phases: list[PhaseResult]) -> str:
    """Compute formal V11.2.1 verdict (APTO / APTO CON RESERVAS / NO APTO)."""
    has_blocker = any(f.severity in ("P0", "P1") for f in findings)
    has_failed_phase = any(p.status == "FALLIDO" for p in phases)
    if has_blocker or has_failed_phase:
        return "NO APTO"

    has_minor = any(f.severity in ("P2", "P3") for f in findings)
    has_no_access = any(p.status == "SIN ACCESO" for p in phases)
    if has_minor or has_no_access:
        return "APTO CON RESERVAS"

    return "APTO"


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
        "| Fase / Herramienta | Estado | Detalle |",
        "| :--- | :--- | :--- |",
    ]
    for ph in phases:
        lines.append(f"| {ph.phase} | `{ph.status}` | {ph.detail} |")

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
            if "error" in b:
                lines.append(f"| {p.url} | ERR | ERR | - | - | - | - |")
                continue
            ov = "Sí" if b.get("mobile_overflow") else "No"
            mnav = "Sí" if b.get("has_mnav_auto") else "No"
            lcp = b.get("mobile_lcp_ms")
            lcp_str = f"{lcp:.0f}" if isinstance(lcp, (int, float)) else "ND"
            cls_str = f"{b.get('mobile_cls', 0.0):.4f}"
            lines.append(
                f"| {p.url} | {b.get('console_errors', 0)} | {b.get('failed_requests', 0)} | "
                f"{ov} | {mnav} | {lcp_str} | {cls_str} |"
            )

    lines.extend(["", f"**Cierre (`GOV-07`):** Dictamen final **`{verdict}`**."])
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Auditor técnico, SEO y de catálogos para Nauscopio (V11.2.1)."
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
        help="Verificar que las páginas auditadas sirven este commit SHA de 40 caracteres en jsDelivr y que el CDN devuelve HTTP 200",
    )
    parser.add_argument(
        "--verify-asset",
        default="",
        help="Filtro opcional de subcadena de activo para --verify-sha (p. ej. report-core.min.css)",
    )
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
    return parser.parse_args(argv)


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
        st, _, xml_body, err = fetch_url(args.sitemap, timeout=args.timeout)
        if st != 200 or not xml_body:
            phases.append(
                PhaseResult("Descubrimiento (sitemap)", "FALLIDO", f"HTTP {st} al leer {args.sitemap}: {err}")
            )
            report = render_markdown_report([], [], [], phases, now_iso)
            print(report)
            return 1
        sitemap_urls = parse_sitemap_urls(xml_body)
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
    r_st, _, r_txt, r_err = fetch_url(robots_url, timeout=args.timeout)
    if r_st == 200:
        has_sitemap_decl = "sitemap-pages.xml" in r_txt.lower()
        has_search_block = "disallow: /search" in r_txt.lower()
        phases.append(
            PhaseResult(
                "Rastreo (robots.txt)",
                "VERIFICADO",
                f"HTTP 200; sitemap-pages={has_sitemap_decl}, disallow_/search={has_search_block}",
            )
        )
    else:
        phases.append(PhaseResult("Rastreo (robots.txt)", "FALLIDO", f"HTTP {r_st}: {r_err}"))

    extra_findings: list[Finding] = []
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
            u = future_map[fut]
            st, final_u, body, err = fut.result()
            if st == 0:
                pa = PageAudit(url=u, final_url=final_u, status_code=0, error=err)
                pa.findings.append(
                    Finding("COD-07.B", "P1", "defecto probado", u, "Error de red al obtener URL", err)
                )
            else:
                pa = analyze_page_html(u, body, status_code=st, final_url=final_u)
            pages.append(pa)

    pages.sort(key=lambda p: p.url)
    phases.append(
        PhaseResult("Auditoría HTTP + HTML/DOM/SEO", "VERIFICADO", f"{len(pages)} páginas procesadas.")
    )

    cross_findings, sync_rows = audit_cross_page(pages, sitemap_urls=sitemap_urls, check_orphans=is_full_run)
    cross_findings = extra_findings + cross_findings

    if args.verify_sha:
        sha_findings, sha_phase = verify_expected_sha(
            pages,
            args.verify_sha,
            asset_filter=args.verify_asset,
            timeout=args.timeout,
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
            )
        )

    report = render_markdown_report(pages, cross_findings, sync_rows, phases, now_iso)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")

    if args.json_out:
        all_findings = [f for p in pages for f in p.findings] + cross_findings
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
