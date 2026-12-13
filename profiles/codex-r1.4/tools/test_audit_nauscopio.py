"""Offline unit tests for tools/audit_nauscopio.py."""

from __future__ import annotations

import sys
import hashlib
import io
from contextlib import redirect_stdout
from pathlib import Path
import unittest
from unittest.mock import patch

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import audit_nauscopio as aud  # noqa: E402


VALID_SHA = "118de66f1587863373f65fdf825315c8a43892f7"


def make_valid_page(
    url: str,
    lang: str = "es",
    mirror_lang: str = "en",
    mirror_url: str = "https://nauscopio.blogspot.com/p/test-en.html",
    extra_body: str = "",
    extra_head: str = "",
) -> str:
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <link rel="canonical" href="{url}"/>
  <link rel="alternate" hreflang="{lang}" href="{url}"/>
  <link rel="alternate" hreflang="{mirror_lang}" href="{mirror_url}"/>
  <meta property="og:image" content="https://example.com/og.png"/>
  <meta name="twitter:image" content="https://example.com/tw.png"/>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets@{VALID_SHA}/v7.9/report-core.min.css"/>
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "TechArticle",
    "datePublished": "2026-11-01T10:00:00+01:00",
    "dateModified": "2026-11-24T12:00:00+01:00",
    "isAccessibleForFree": true
  }}
  </script>
  {extra_head}
</head>
<body>
  <div id="p52-report" lang="{lang}" class="light">
    <nav aria-label="Principal"><a id="p52-lang-toggle" href="{mirror_url}">EN</a></nav>
    <main>
      <h1>Informe de prueba</h1>
      {extra_body}
    </main>
  </div>
</body>
</html>"""


class AuditNauscopioTests(unittest.TestCase):

    def test_catalogue_links_respect_origin(self):
        page = "https://nauscopio.blogspot.com/p/base.html"
        external = [
            "https://www.supersonido.es/p/modelo", "//example.org/p/otro.html",
            "https://nauscopio.blogspot.com.example.org/p/otro", "https://nauscopio.blogspot.com:8443/p/otro",
            "mailto:/p/otro", "ftp://nauscopio.blogspot.com/p/otro",
            "https://nauscopio.blogspot.com@example.org/p/otro",
        ]
        for href in external:
            with self.subTest(href=href):
                parsed = aud.analyze_page_html(page, '<a href="' + href + '">X</a>')
                self.assertEqual(parsed.internal_p_links, [])

    def test_catalogue_internal_broken_link_still_detected(self):
        page = "https://nauscopio.blogspot.com/p/base.html"
        missing = "https://nauscopio.blogspot.com/p/falta.html"
        for href in ("/p/falta.html?m=1#x", missing, "//NAUSCOPIO.BLOGSPOT.COM/p/falta.html",
                     "https://nauscopio.blogspot.com:443/p/falta.html", "falta.html", "../p/falta.html"):
            with self.subTest(href=href):
                parsed = aud.analyze_page_html(page, '<a href="' + href + '">X</a>')
                self.assertEqual(parsed.internal_p_links, [missing])
                issues, _ = aud.audit_cross_page([parsed], [page], check_orphans=False)
                problems = [f for f in issues if f.rule_id=="CNT-06" and f.evidence==missing]
                self.assertEqual(len(problems), 1)
                self.assertEqual(problems[0].severity, "P1")

    def test_origin_tracks_site_and_preserves_affiliate_checks(self):
        page = "https://blog.example.org/p/base.html"
        body = ('<a href="https://blog.example.org/p/interna.html">In</a>'
                '<a href="https://otra.example/p/tienda?tag=uno">Ex</a>')
        res = aud.analyze_page_html(page, body)
        self.assertEqual(res.internal_p_links, ["https://blog.example.org/p/interna.html"])
        self.assertTrue(any("tag" in str(f) for f in res.findings))

    def test_sitemap_and_link_default_port_equivalence(self):
        for scheme, port in (("https", 443), ("http", 80)):
            with self.subTest(scheme=scheme):
                site = f"{scheme}://blog.example.org:{port}"
                source = site + "/p/base.html"
                audit = aud.analyze_page_html(source, '<a href="/p/a.html">A</a>')
                issues, _ = aud.audit_cross_page([audit], [source, site + "/p/a.html"], check_orphans=False)
                self.assertFalse(any(f.rule_id == "CNT-06" for f in issues))

    def test_scheme_change_is_not_a_broken_internal_link(self):
        for scheme, other in (("https", "http"), ("http", "https")):
            for port in ("", ":8181"):
                with self.subTest(scheme=scheme, port=port):
                    page = f"{scheme}://blog.example.org{port}/p/base.html"
                    href = f"{other}://blog.example.org{port}/p/a.html?tag=uno"
                    audit = aud.analyze_page_html(page, '<a href="' + href + '">A</a>')
                    self.assertEqual(audit.internal_p_links, [])
                    self.assertTrue(any("tag=uno" in f.evidence for f in audit.findings if f.evidence))
                    if other == "http":
                        self.assertTrue(any("http://" in f.message for f in audit.findings))

    def test_comment_stripping_avoids_false_positives(self) -> None:
        url = "https://nauscopio.blogspot.com/p/indice-informes-tecnicos.html"
        embargoed = """
        <!-- DESCOMENTAR AL PUBLICAR
        <div class="indice-card"><img src="null"/><svg height="auto"></svg></div>
        TODO pendiente de redactar
        -->
        """
        html = make_valid_page(
            url,
            extra_body=embargoed + '<div class="indice-card"><a href="/p/amp1.html">Amp 1</a></div>',
        )
        res = aud.analyze_page_html(url, html)
        self.assertEqual(res.indice_cards, 1)
        self.assertEqual(res.findings, [])

    def test_detects_single_page_defects(self) -> None:
        url = "https://nauscopio.blogspot.com/p/defectuoso.html"
        bad_head = """
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets@main/v7.9/report-core.min.css"/>
        <script type="application/ld+json">{ invalid json </script>
        """
        bad_body = """
        <div role="navigation">Nav</div>
        <svg height="auto" viewBox="0 0 10 10"></svg>
        <img src="undefined" alt="rota"/>
        <a href="https://tienda.example.com/item?tag=afiliado" target="_blank">Comprar</a>
        <p>Texto con TODO visible</p>
        """
        html = f"""<!DOCTYPE html>
        <html lang="es">
        <head>
          <link rel="canonical" href="https://nauscopio.blogspot.com/p/otro.html"/>
          <link rel="alternate" hreflang="en" href=""/>
          {bad_head}
        </head>
        <body>
          <div id="p52-report" lang="en" class="light">
            {bad_body}
          </div>
        </body>
        </html>"""
        res = aud.analyze_page_html(url, html)
        rules = {f.rule_id for f in res.findings}
        self.assertIn("COD-07.C", rules)
        self.assertIn("COD-07.F", rules)
        self.assertIn("COD-03/REG-03", rules)
        self.assertIn("COD-03", rules)
        self.assertIn("GOV-04", rules)
        self.assertIn("CNT-01", rules)
        self.assertIn("CNT-06", rules)

    def test_hreflang_reciprocity_pass_and_fail(self) -> None:
        es_url = "https://nauscopio.blogspot.com/p/test-es.html"
        en_url = "https://nauscopio.blogspot.com/p/test-en.html"
        es_page = aud.analyze_page_html(es_url, make_valid_page(es_url, "es", "en", en_url))
        en_page = aud.analyze_page_html(en_url, make_valid_page(en_url, "en", "es", es_url))

        findings_ok, _ = aud.audit_cross_page([es_page, en_page], check_orphans=False)
        self.assertEqual(findings_ok, [])

        # Break reciprocity from EN back to ES
        en_broken = aud.analyze_page_html(
            en_url, make_valid_page(en_url, "en", "de", "https://nauscopio.blogspot.com/p/test-de.html")
        )
        findings_bad, _ = aud.audit_cross_page([es_page, en_broken], check_orphans=False)
        self.assertTrue(any(f.rule_id == "COD-07.C/CNT-05" for f in findings_bad))

    def test_quadruple_sync_detects_mismatch(self) -> None:
        idx_url = "https://nauscopio.blogspot.com/p/indice-informes-tecnicos.html"
        front_url = "https://nauscopio.blogspot.com/p/portada.html"
        idx_head = """
        <script type="application/ld+json">
        {
          "@context": "https://schema.org",
          "@type": "CollectionPage",
          "hasPart": [{"@type": "TechArticle"}, {"@type": "TechArticle"}]
        }
        </script>
        """
        idx_body = """
        <div class="na-filter-pills"><button>Todos (2)</button></div>
        <div class="indice-card"><a href="/p/a.html">A</a></div>
        """
        front_body = """
        <script id="nauscopio-source-counts" type="application/json">
        {"amplificadores": 1, "comparativas": 1, "altavoces": 0, "articulos": 0, "herramientas": 0}
        </script>
        """
        idx_page = aud.analyze_page_html(idx_url, make_valid_page(idx_url, extra_head=idx_head, extra_body=idx_body))
        front_page = aud.analyze_page_html(front_url, make_valid_page(front_url, extra_body=front_body))

        findings, sync_rows = aud.audit_cross_page([idx_page, front_page], check_orphans=False)
        self.assertEqual(len(sync_rows), 1)
        self.assertTrue(any(f.rule_id == "CNT-06" and "Desincronización" in f.message for f in findings))

    def test_spanish_todo_word_not_flagged(self) -> None:
        url = "https://nauscopio.blogspot.com/p/es-todo.html"
        html = make_valid_page(
            url,
            extra_body="<p>Todo el sistema funciona y todo está medido.</p>",
        )
        res = aud.analyze_page_html(url, html)
        self.assertEqual(res.findings, [])

    def test_verdict_and_markdown_rendering(self) -> None:
        phases = [aud.PhaseResult("HTTP", "VERIFICADO", "OK")]
        self.assertEqual(aud.compute_verdict([], phases), "APTO")
        self.assertEqual(
            aud.compute_verdict([aud.Finding("COD-03", "P2", "defecto probado", "u", "m")], phases),
            "APTO CON RESERVAS",
        )
        self.assertEqual(
            aud.compute_verdict([aud.Finding("GOV-04", "P1", "defecto probado", "u", "m")], phases),
            "NO APTO",
        )

        md = aud.render_markdown_report([], [], [], phases, "2026-11-25 11:00 UTC")
        self.assertIn("**`APTO`**", md)
        self.assertIn("## 1. Registro de fases y capacidades", md)

    def test_rate_limit_helper_and_browser_delay_arg(self) -> None:
        self.assertTrue(aud.is_rate_limited_response(429, "https://nauscopio.blogspot.com/"))
        self.assertTrue(aud.is_rate_limited_response(200, "https://www.google.com/sorry/index"))
        self.assertFalse(aud.is_rate_limited_response(404, "https://nauscopio.blogspot.com/missing"))
        args = aud.parse_args(
            ["--browser-delay", "2.5", "--verify-sha", VALID_SHA, "--verify-asset", "report-core.min.css", "--skip-soft-404"]
        )
        self.assertEqual(args.browser_delay, 2.5)
        self.assertEqual(args.verify_sha, VALID_SHA)
        self.assertEqual(args.verify_asset, "report-core.min.css")
        self.assertTrue(args.skip_soft_404)

    def test_detects_duplicate_og_and_twitter_images(self) -> None:
        url = "https://nauscopio.blogspot.com/p/dup-og.html"
        dup_head = """
        <meta property="og:image" content="https://example.com/og2.png"/>
        <meta name="twitter:image" content="https://example.com/tw2.png"/>
        """
        res = aud.analyze_page_html(url, make_valid_page(url, extra_head=dup_head))
        self.assertEqual(res.og_image_count, 2)
        self.assertEqual(res.twitter_image_count, 2)
        dup_msgs = [f.message for f in res.findings if f.rule_id == "COD-05/REG-23"]
        self.assertEqual(len(dup_msgs), 2)

    def test_verify_expected_sha_pass_mismatch_and_cdn_fail(self) -> None:
        url = "https://nauscopio.blogspot.com/p/test-es.html"
        page = aud.analyze_page_html(url, make_valid_page(url))

        digest = hashlib.sha256(b"body{}").hexdigest()

        def ok_fetch(u: str, timeout: int = 20):
            return 200, u, b"body{}", "text/css", ""

        findings_ok, phase_ok = aud.verify_expected_sha(
            [page], VALID_SHA, asset_filter="report-core.min.css", fetch_fn=ok_fetch,
            expected_digests={"v7.9/report-core.min.css": digest}, required_pages=[url]
        )
        self.assertEqual(findings_ok, [])
        self.assertEqual(phase_ok.status, "VERIFICADO")

        other_sha = "a" * 40
        findings_mismatch, phase_mismatch = aud.verify_expected_sha(
            [page], other_sha, asset_filter="report-core.min.css", fetch_fn=ok_fetch
        )
        self.assertEqual(phase_mismatch.status, "FALLIDO")
        self.assertTrue(any("SHA activo distinto al esperado" in f.message for f in findings_mismatch))

        def fail_fetch(u: str, timeout: int = 20):
            return 404, u, b"", "", "HTTP Error 404"

        findings_cdn, phase_cdn = aud.verify_expected_sha(
            [page], VALID_SHA, asset_filter="report-core.min.css", fetch_fn=fail_fetch
        )
        self.assertEqual(phase_cdn.status, "FALLIDO")
        self.assertTrue(any("HTTP 200" in f.message for f in findings_cdn))

        findings_bad_sha, phase_bad_sha = aud.verify_expected_sha([page], "main", fetch_fn=ok_fetch)
        self.assertEqual(phase_bad_sha.status, "FALLIDO")
        self.assertTrue(any("SHA esperado inválido" in f.message for f in findings_bad_sha))

    def test_check_soft_404_pass_and_fail(self) -> None:
        ok_404 = lambda u, timeout=20: (404, u, "", "Not Found")
        f_404, ph_404 = aud.check_soft_404("https://nauscopio.blogspot.com", fetch_fn=ok_404)
        self.assertEqual(f_404, [])
        self.assertEqual(ph_404.status, "VERIFICADO")

        ok_410 = lambda u, timeout=20: (410, u, "", "Gone")
        f_410, ph_410 = aud.check_soft_404("https://nauscopio.blogspot.com", fetch_fn=ok_410)
        self.assertEqual(f_410, [])
        self.assertEqual(ph_410.status, "VERIFICADO")

        soft_200 = lambda u, timeout=20: (200, u, "<html>Página no encontrada</html>", "")
        f_200, ph_200 = aud.check_soft_404("https://nauscopio.blogspot.com", fetch_fn=soft_200)
        self.assertEqual(ph_200.status, "FALLIDO")
        self.assertEqual(len(f_200), 1)
        self.assertEqual(f_200[0].rule_id, "COD-07.B")

        net_err = lambda u, timeout=20: (0, u, "", "timeout")
        f_0, ph_0 = aud.check_soft_404("https://nauscopio.blogspot.com", fetch_fn=net_err)
        self.assertEqual(f_0, [])
        self.assertEqual(ph_0.status, "SIN ACCESO")

    def test_ia_index_and_has_part_count_sync(self) -> None:
        counts = {"audio": {"hasPartCount": 20}, "ia": {"hasPartCount": 1}}
        self.assertEqual(aud._sum_source_counts(counts, "audio", "es"), 20)
        self.assertEqual(aud._sum_source_counts(counts, "ia", "es"), 1)

        idx_url = "https://nauscopio.blogspot.com/p/indice-ia-y-sistemas.html"
        front_url = "https://nauscopio.blogspot.com/p/portada.html"
        idx_head = """
        <script type="application/ld+json">
        {"@context": "https://schema.org", "@type": "CollectionPage", "hasPart": [{"@type": "TechArticle"}]}
        </script>
        """
        idx_body = '<div class="ai-index-card"><a href="/p/ia1.html">IA 1</a></div>'
        front_body = """
        <script id="nauscopio-source-counts" type="application/json">
        {"ia": {"hasPartCount": 1}}
        </script>
        """
        idx_page = aud.analyze_page_html(idx_url, make_valid_page(idx_url, extra_head=idx_head, extra_body=idx_body))
        front_page = aud.analyze_page_html(front_url, make_valid_page(front_url, extra_body=front_body))
        findings, sync_rows = aud.audit_cross_page(
            [idx_page, front_page],
            sitemap_urls=[
                idx_url,
                front_url,
                "https://nauscopio.blogspot.com/p/ia1.html",
                "https://nauscopio.blogspot.com/p/test-en.html",
            ],
            check_orphans=False,
        )
        self.assertEqual(findings, [])
        self.assertEqual(len(sync_rows), 1)
        self.assertEqual(sync_rows[0]["vertical"], "ia")
        self.assertEqual(sync_rows[0]["cards"], 1)
        self.assertEqual(sync_rows[0]["has_part"], 1)

    def test_iso_8601_date_only_valid_and_naive_datetime_flagged(self) -> None:
        url = "https://nauscopio.blogspot.com/p/test-dates.html"
        valid_date_only = (
            '<script type="application/ld+json">'
            '{"@context":"https://schema.org","@type":"TechArticle",'
            '"datePublished":"2026-11-30","dateModified":"2026-11-30T12:00:00+01:00"}'
            "</script>"
        )
        ok_page = aud.analyze_page_html(url, make_valid_page(url, extra_head=valid_date_only))
        self.assertEqual([f for f in ok_page.findings if f.rule_id == "COD-07.F"], [])

        naive_dt = (
            '<script type="application/ld+json">'
            '{"@context":"https://schema.org","@type":"TechArticle",'
            '"datePublished":"2026-11-30","dateModified":"2026-11-30T12:00:00"}'
            "</script>"
        )
        naive_page = aud.analyze_page_html(url, make_valid_page(url, extra_head=naive_dt))
        naive_f = [f for f in naive_page.findings if f.rule_id == "COD-07.F"]
        self.assertEqual(len(naive_f), 1)
        self.assertIn("sin zona horaria", naive_f[0].message)

        bad_fmt = (
            '<script type="application/ld+json">'
            '{"@context":"https://schema.org","@type":"TechArticle",'
            '"datePublished":"30/11/2026"}'
            "</script>"
        )
        bad_page = aud.analyze_page_html(url, make_valid_page(url, extra_head=bad_fmt))
        bad_f = [f for f in bad_page.findings if f.rule_id == "COD-07.F"]
        self.assertEqual(len(bad_f), 1)
        self.assertIn("formato ISO 8601 inválido", bad_f[0].message)

    def test_calendar_dates(self):
        for value in ("2026-02-29", "2026-13-01", "2026-04-31T12:00Z",
                      "2026-11-30T25:00Z", "2026-11-30T12:00+01:99"):
            with self.subTest(value=value):
                issues = []
                aud._inspect_json_ld({"dateModified": value}, issues)
                self.assertEqual(len(issues), 1)
        for value in ("2024-02-29", "2026-11-30T12:00Z", "2026-11-30T12:00:00+01:00"):
            issues = []
            aud._inspect_json_ld({"datePublished": value}, issues)
            self.assertEqual(issues, [])

    def test_required_and_optional_phases_exit_codes(self):
        for status in ("SIN ACCESO", "NO EJECUTADO"):
            required = [aud.PhaseResult("HTTP", status, "pendiente")]
            optional = [aud.PhaseResult("Browser", status, "pendiente", required=False)]
            self.assertEqual(aud.compute_verdict([], required), "NO APTO")
            self.assertEqual(aud.compute_exit_code([], required), 2)
            self.assertEqual(aud.compute_verdict([], optional), "APTO CON RESERVAS")
            self.assertEqual(aud.compute_exit_code([], optional), 0)
            defect = [aud.Finding("COD-03", "P2", "defecto probado", "u", "m")]
            self.assertEqual(aud.compute_exit_code(defect, required), 1)
        risk = [aud.Finding("COD-08", "P1", "riesgo", "u", "m")]
        self.assertEqual(aud.compute_exit_code(risk, []), 0)
        self.assertEqual(aud.compute_verdict(risk, []), "APTO CON RESERVAS")

    def test_robots_actual_directives_not_comments(self):
        base = "https://nauscopio.blogspot.com"
        good = f"User-agent: *\nDisallow: /search\nSitemap: {base}/sitemap.xml\nSitemap: {base}/sitemap-pages.xml"
        self.assertEqual(aud.check_robots(base, 200, good, "")[1].status, "VERIFICADO")
        for bad in ("<html>HTTP 200</html>", good.replace("Disallow:", "# Disallow:"),
                    good.replace("Sitemap:", "# Sitemap:"),
                    good.replace("User-agent: *", "User-agent: unrelatedbot")):
            findings, phase = aud.check_robots(base, 200, bad, "")
            self.assertEqual(phase.status, "FALLIDO")
            self.assertTrue(findings)
        self.assertEqual(aud.check_robots(base, 0, "", "timeout")[1].status, "SIN ACCESO")

    def test_sha_requires_expected_bytes_and_explicit_page_coverage(self):
        url = "https://nauscopio.blogspot.com/p/test-es.html"
        other = "https://nauscopio.blogspot.com/p/other.html"
        page = aud.analyze_page_html(url, make_valid_page(url))
        unrelated = aud.PageAudit(other, status_code=200)
        digest = hashlib.sha256(b"body{}").hexdigest()
        digests = {"v7.9/report-core.min.css": digest}
        def css(u, timeout=20):
            return 200, u, b"body{}", "text/css", ""
        def html(u, timeout=20):
            return 200, u, b"<html>not css</html>", "text/html", ""
        def wrong_bytes(u, timeout=20):
            return 200, u, b"body{color:red}", "text/css", ""
        options = dict(asset_filter="report-core.min.css", expected_digests=digests)
        self.assertEqual(aud.verify_expected_sha([page, unrelated], VALID_SHA,
                         fetch_fn=css, **options)[1].status, "VERIFICADO")
        for fetch in (html, wrong_bytes):
            findings, phase = aud.verify_expected_sha([page], VALID_SHA, fetch_fn=fetch, **options)
            self.assertEqual(phase.status, "FALLIDO")
            self.assertTrue(findings)
        self.assertEqual(aud.verify_expected_sha([page], VALID_SHA, fetch_fn=css,
                         asset_filter="report-core.min.css")[1].status, "NO EJECUTADO")
        self.assertEqual(aud.verify_expected_sha([page, unrelated], VALID_SHA,
                         fetch_fn=css, required_pages=[other], **options)[1].status, "FALLIDO")
        self.assertEqual(aud.verify_expected_sha([page], VALID_SHA, fetch_fn=css,
                         required_pages=[other], **options)[1].status, "NO EJECUTADO")

    def test_main_returns_defect_or_incomplete_without_network(self):
        base = "https://nauscopio.blogspot.com"
        url = base + "/p/test-es.html"
        robots = f"User-agent: *\nDisallow: /search\nSitemap: {base}/sitemap.xml\nSitemap: {base}/sitemap-pages.xml"
        for status, body, expected in ((200, make_valid_page(url), 0),
                                       (404, "", 1), (0, "", 2)):
            with self.subTest(status=status):
                def fake_fetch(u, timeout=20):
                    if u.endswith("/robots.txt"):
                        return 200, u, robots, ""
                    if u == url:
                        return status, u, body, "timeout" if status == 0 else ""
                    self.fail(f"unexpected fetch: {u}")
                with patch.object(aud, "fetch_url", fake_fetch), redirect_stdout(io.StringIO()):
                    self.assertEqual(aud.main(["--url", url, "--skip-soft-404"]), expected)


    def test_orphans_require_complete_catalog_coverage(self):
        base = "https://nauscopio.blogspot.com/p/"
        report = aud.PageAudit(base + "fixture.html", status_code=200)
        catalogs = [aud.PageAudit(base + slug, status_code=200)
                    for slug in sorted(set(aud.INDEX_SPECS) | set(aud.FRONT_PAGES))]
        self.assertTrue(aud.orphan_catalogs_missing([report]))
        findings, _ = aud.audit_cross_page([report], sitemap_urls=[report.url])
        self.assertFalse(any("huérfana" in f.message for f in findings))
        self.assertFalse(aud.orphan_catalogs_missing(catalogs + [report]))
        findings, _ = aud.audit_cross_page(catalogs + [report],
                        sitemap_urls=[p.url for p in catalogs + [report]])
        self.assertTrue(any("huérfana" in f.message and f.url == report.url for f in findings))
        catalogs[0].status_code = 0
        findings, _ = aud.audit_cross_page(catalogs + [report],
                        sitemap_urls=[p.url for p in catalogs + [report]])
        self.assertFalse(any("huérfana" in f.message for f in findings))


if __name__ == "__main__":
    unittest.main()
