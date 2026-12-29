"""Offline unit tests for tools/audit_nauscopio.py."""

from __future__ import annotations

import gc
import weakref
import sys
import hashlib
import io
from concurrent.futures import Future
from contextlib import redirect_stdout
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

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


class PageParserMarkerTests(unittest.TestCase):
    def test_text_does_not_scan_open_tags(self):
        class Stack(list):
            def __iter__(self):
                raise AssertionError("Unexpected ancestor scan")

        parser = aud.PageParser()
        parser.feed("<ul>" + "<li>x" * 100)
        parser._marker_exclusions = Stack(parser._marker_exclusions)
        parser.feed("TODO<pre>[[</pre>pendiente de redactar")
        parser.close()
        self.assertEqual(parser.visible_markers, ["TODO", "pendiente de redactar"])

    def test_nested_exclusions_and_empty_elements(self):
        parser = aud.PageParser()
        parser.feed("<pre><code>TODO<br/>[[</code><pre></pre>TODO</pre>")
        parser.feed("<style>TODO</style><script>[[</script>")
        parser.feed("<code/><pre/><script/><style/><img src='x'>TODO")
        parser.close()
        self.assertEqual(parser.visible_markers, ["TODO"])

    def test_mismatched_closes_use_the_popped_tag(self):
        parser = aud.PageParser()
        parser.feed("</pre><pre><b></pre>TODO</span>[[")
        parser.feed("<div><code></div>TODO</code>pendiente de redactar")
        parser.close()
        self.assertEqual(parser.visible_markers, ["[[", "TODO", "pendiente de redactar"])

    def test_marker_exclusions_match_open_ancestors(self):
        parser = aud.PageParser()
        # Expected open tags follow the original one-pop rule, even for mismatched closes.
        steps = (
            ("</pre>", ""), ("<pre>", "pre"), ("<co", "pre"), ("de>", "pre code"),
            ("<br>", "pre code"), ("<img/>", "pre code"), ("<b>", "pre code b"),
            ("</code>", "pre code"), (None, "pre code"), ("</div>", "pre"),
            ("<style>", "pre style"), ("</style>", "pre"), ("</pre>", ""),
            ("<script>", "script"), ("</script>", ""), ("<div>", "div"),
            ("<pre/>", "div"), ("<code>", "div code"), ("</div>", "div"),
        )
        for chunk, opened in steps:
            with self.subTest(chunk=chunk, opened=opened):
                if chunk is None:
                    parser.reset()
                else:
                    parser.feed(chunk)
                tags = opened.split()
                expected = [any(t in {"pre", "code", "script", "style"} for t in tags[:i])
                            for i in range(len(tags) + 1)]
                self.assertEqual(parser._marker_exclusions, expected)

    def test_incremental_feed_and_reset_keep_open_tags(self):
        parser = aud.PageParser()
        parser.feed("<co")
        parser.feed("de>TODO<br>")
        # HTMLParser.reset discards pending input but keeps PageParser state.
        parser.reset()
        parser.feed("TODO</co")
        parser.feed("de>[[")
        parser.close()
        self.assertEqual(parser.visible_markers, ["[["])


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

    def test_reciprocity_reuses_prefix_and_keeps_duplicate_findings(self):
        def page(name, *links):
            return aud.PageAudit(
                url=f"https://example.org/p/{name}", status_code=200,
                hreflangs=[("en", link) for link in links],
            )

        a, b, c = page("a", "t", "t"), page("b", "t"), page("c", "t", "t")
        target = page("t", "", "b#part", "/p/a?m=1")
        target.final_url = "https://example.org/other/t"
        with patch.object(aud, "urljoin", wraps=aud.urljoin) as join:
            findings, _ = aud.audit_cross_page([a, b, c, target])
        self.assertEqual([(f.url, f.rule_id) for f in findings],
                         [(c.url, "COD-07.C/CNT-05")] * 2)
        # Each non-empty link needs at most one forward and one reverse lookup.
        self.assertLessEqual(join.call_count, 2 * 7)

        target.hreflangs.clear()
        findings, _ = aud.audit_cross_page([a, target])
        self.assertEqual([f.url for f in findings], [a.url, a.url])

    def test_reciprocity_does_not_retain_expanded_relative_urls_per_link(self):
        class TrackedURL(str):
            pass

        root = "https://example.org/" + "x" * 4096 + "/"
        names = [str(i) for i in range(8)]
        pages = [aud.PageAudit(root + name, status_code=200,
                               hreflangs=[("en", other + "?track") for other in names])
                 for name in names]
        pages[-1].hreflangs.append(("x-default", "0?check"))
        normalize = aud.normalize_url
        refs = []
        retained = []

        def track(url):
            value = normalize(url)
            if url.endswith("?track"):
                value = TrackedURL(value)
                refs.append(weakref.ref(value))
            elif url.endswith("?check"):
                # Sample during the crossing, before the local index is released.
                gc.collect()
                retained.append(sum(ref() is not None for ref in refs))
            return value

        with patch.object(aud, "normalize_url", track):
            self.assertEqual(aud.audit_cross_page(pages, check_orphans=False), ([], []))
        self.assertTrue(refs)
        self.assertTrue(retained)
        self.assertLessEqual(max(retained), len(pages) + 1)

    def test_reciprocity_stops_before_malformed_link_and_resumes_in_order(self):
        a, b, t = ("https://example.org/" + name for name in "abt")
        first = aud.PageAudit(a, status_code=200, hreflangs=[("en", t)] * 2)
        second = aud.PageAudit(b, status_code=200, hreflangs=[("es", t)])
        target = aud.PageAudit(t, status_code=200,
                               hreflangs=[("x-default", a), ("es", "http://[")])
        with patch.object(aud, "urljoin", wraps=aud.urljoin) as join:
            with self.assertRaises(ValueError):
                aud.audit_cross_page([first, second, target])
        # Only the query from b needs the invalid suffix.
        self.assertEqual([call.args for call in join.call_args_list][-2:],
                         [(b, t), (t, "http://[")])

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

    def test_processed_responses_released_during_analysis(self):
        class Body(str):
            pass

        # Complete every download before analysis. No worker can still own a result.
        def submit(pool, fn, *args):
            future = Future()
            future.set_result(fn(*args))
            return future

        base = "https://example.org"
        urls = [f"{base}/p/{i}.html" for i in range(3)]
        robots = f"User-agent: *\nDisallow: /search\nSitemap: {base}/sitemap.xml\nSitemap: {base}/sitemap-pages.xml"
        processed = []

        def fetch(url, timeout):
            if url.endswith("/robots.txt"):
                return 200, url, robots, ""
            return 200, url, Body(make_valid_page(url)), ""

        analyze = aud.analyze_page_html
        cross_page = aud.audit_cross_page

        def assert_released():
            gc.collect()
            self.assertTrue(all(ref() is None for ref in processed), "Processed body retained")

        def inspect_page(url, body, **kwargs):
            assert_released()
            page = analyze(url, body, **kwargs)
            processed.append(weakref.ref(body))
            return page

        def check(pages, **kwargs):
            self.assertEqual([p.url for p in pages], urls)
            self.assertEqual(len(processed), len(urls))
            assert_released()
            return cross_page(pages, **kwargs)

        args = ["--base-url", base, "--skip-soft-404"]
        for url in reversed(urls):
            args.extend(["--url", url])
        with (
            patch.object(aud.ThreadPoolExecutor, "submit", submit),
            patch.object(aud, "fetch_url", fetch),
            patch.object(aud, "analyze_page_html", inspect_page),
            patch.object(aud, "audit_cross_page", side_effect=check) as cross,
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(aud.main(args), 0)
        cross.assert_called_once()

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

    def test_void_tags_inside_filter_pills_do_not_leak_depth(self):
        html = (
            '<div class="na-filter-pills"><button>Todos (3)</button><br><img src="x.png" alt="i"></div>'
            '<p>Texto fuera (99)</p>'
        )
        parser = aud.PageParser("https://nauscopio.blogspot.com/p/indice.html")
        parser.feed(html)
        self.assertEqual(parser._filter_pills_depth, 0)
        self.assertEqual(parser.filter_pills_texts, ["Todos (3)"])

    def test_browser_rate_limited_no_false_defects_and_renders_429(self):
        import types

        class FakeRes:
            def __init__(self, status, url):
                self.status = status
                self.url = url

        class FakePage:
            def __init__(self, is_mobile=False):
                self.handlers = {}
                self.is_mobile = is_mobile

            def on(self, event, fn):
                self.handlers[event] = fn

            def goto(self, url, **_):
                if "response" in self.handlers:
                    self.handlers["response"](FakeRes(429, url))

            def wait_for_timeout(self, _):
                pass

            def evaluate(self, _):
                return {"overflow": True, "hasMnav": False, "lcp": 4000, "cls": 0.5}

            def close(self):
                pass

        class FakeCtx:
            def __init__(self, is_mobile=False):
                self.is_mobile = is_mobile

            def add_init_script(self, _):
                pass

            def new_page(self):
                return FakePage(self.is_mobile)

            def close(self):
                pass

        class FakeBrowser:
            def new_context(self, viewport=None):
                return FakeCtx(is_mobile=(viewport or {}).get("width") == 375)

            def close(self):
                pass

        class FakePlaywright:
            def __enter__(self):
                self.chromium = types.SimpleNamespace(launch=Mock(return_value=FakeBrowser()))
                return self

            def __exit__(self, *args):
                return False

        fake_mod = types.ModuleType("playwright.sync_api")
        fake_pw = FakePlaywright()
        fake_mod.sync_playwright = lambda: fake_pw
        fake_pkg = types.ModuleType("playwright")
        fake_pkg.__spec__ = object()
        fake_pkg.sync_api = fake_mod

        pa = aud.PageAudit("https://nauscopio.blogspot.com/p/test-429.html", status_code=200)
        with patch.dict("sys.modules", {"playwright": fake_pkg, "playwright.sync_api": fake_mod}):
            phase = aud.run_browser_checks([pa], delay_sec=0)
        self.assertEqual(phase.status, "SIN ACCESO")
        self.assertEqual(pa.findings, [])
        self.assertEqual(pa.browser, {"rate_limited": True})
        md = aud.render_markdown_report([pa], [], [], [phase], "2026-12-15")
        fake_pw.chromium.launch.assert_called_once_with(channel="msedge", headless=True, chromium_sandbox=True)
        self.assertIn("| https://nauscopio.blogspot.com/p/test-429.html | 429 | 429 | - | - | - | - |", md)

    def test_browser_mobile_console_errors_and_exception_phase_status(self):
        import types

        class FakeConsoleMsg:
            type = "error"
            text = "Mobile JS crash"

        class FakePage:
            def __init__(self, is_mobile=False, fail=False):
                self.handlers = {}
                self.is_mobile = is_mobile
                self.fail = fail

            def on(self, event, fn):
                self.handlers[event] = fn

            def goto(self, url, **_):
                if self.fail:
                    raise RuntimeError("Timeout 30000ms exceeded")
                if self.is_mobile and "console" in self.handlers:
                    self.handlers["console"](FakeConsoleMsg())

            def wait_for_timeout(self, _):
                pass

            def evaluate(self, _):
                return {"overflow": False, "hasMnav": True, "lcp": 500, "cls": 0.0}

            def close(self):
                pass

        class FakeCtx:
            def __init__(self, is_mobile=False, fail=False):
                self.is_mobile = is_mobile
                self.fail = fail

            def add_init_script(self, _):
                pass

            def new_page(self):
                return FakePage(self.is_mobile, self.fail)

            def close(self):
                pass

        def run_with(fail=False):
            class FakeBrowser:
                def new_context(self, viewport=None):
                    return FakeCtx(is_mobile=(viewport or {}).get("width") == 375, fail=fail)

                def close(self):
                    pass

            class FakePlaywright:
                def __enter__(self):
                    self.chromium = types.SimpleNamespace(launch=Mock(return_value=FakeBrowser()))
                    return self

                def __exit__(self, *args):
                    return False

            fake_mod = types.ModuleType("playwright.sync_api")
            fake_mod.sync_playwright = lambda: FakePlaywright()
            fake_pkg = types.ModuleType("playwright")
            fake_pkg.__spec__ = object()
            fake_pkg.sync_api = fake_mod
            pa = aud.PageAudit("https://nauscopio.blogspot.com/p/mob.html", status_code=200)
            with patch.dict("sys.modules", {"playwright": fake_pkg, "playwright.sync_api": fake_mod}):
                phase = aud.run_browser_checks([pa], delay_sec=0)
            return pa, phase

        pa_mob, phase_mob = run_with(fail=False)
        self.assertEqual(phase_mob.status, "VERIFICADO")
        self.assertTrue(any("Mobile JS crash" in f.evidence for f in pa_mob.findings))
        self.assertEqual(aud.compute_exit_code(pa_mob.findings, [phase_mob]), 1)

        pa_err, phase_err = run_with(fail=True)
        self.assertEqual(phase_err.status, "SIN ACCESO")
        self.assertTrue(any(f.kind == "pendiente" and "Playwright" in f.message for f in pa_err.findings))
        self.assertFalse(any(f.kind == "defecto probado" for f in pa_err.findings))
        self.assertEqual(aud.compute_exit_code(pa_err.findings, [phase_err]), 2)

    def test_browser_429_then_mobile_timeout_and_subresource_429_preserves_404(self):
        import types

        class FakeRes:
            def __init__(self, status, url, resource_type="document"):
                self.status = status
                self.url = url
                self.request = types.SimpleNamespace(resource_type=resource_type)

        def run_scenario(mode):
            class FakePage:
                def __init__(self, is_mobile=False):
                    self.handlers = {}
                    self.is_mobile = is_mobile

                def on(self, event, fn):
                    self.handlers[event] = fn

                def goto(self, url, **_):
                    if mode == "doc429_then_timeout":
                        if not self.is_mobile:
                            self.handlers["response"](FakeRes(429, url, "document"))
                        else:
                            raise RuntimeError("Timeout 30000ms exceeded")
                    elif mode == "404_and_subresource429":
                        if not self.is_mobile:
                            self.handlers["response"](FakeRes(404, url + "?missing.js", "script"))
                        else:
                            self.handlers["response"](FakeRes(429, "https://cdn.example/other.png", "image"))

                def wait_for_timeout(self, _):
                    pass

                def evaluate(self, _):
                    return {"overflow": False, "hasMnav": True, "lcp": 400, "cls": 0.0}

                def close(self):
                    pass

            class FakeCtx:
                def __init__(self, is_mobile=False):
                    self.is_mobile = is_mobile

                def add_init_script(self, _):
                    pass

                def new_page(self):
                    return FakePage(self.is_mobile)

                def close(self):
                    pass

            class FakeBrowser:
                def new_context(self, viewport=None):
                    return FakeCtx(is_mobile=(viewport or {}).get("width") == 375)

                def close(self):
                    pass

            class FakePlaywright:
                def __enter__(self):
                    if mode == "launch_fail":
                        raise RuntimeError("Microsoft Edge is not installed")
                    self.chromium = types.SimpleNamespace(launch=Mock(return_value=FakeBrowser()))
                    return self

                def __exit__(self, *args):
                    return False

            fake_mod = types.ModuleType("playwright.sync_api")
            fake_mod.sync_playwright = lambda: FakePlaywright()
            fake_pkg = types.ModuleType("playwright")
            fake_pkg.__spec__ = object()
            fake_pkg.sync_api = fake_mod
            pa = aud.PageAudit("https://nauscopio.blogspot.com/p/case.html", status_code=200)
            with patch.dict("sys.modules", {"playwright": fake_pkg, "playwright.sync_api": fake_mod}):
                phase = aud.run_browser_checks([pa], delay_sec=0)
            return pa, phase

        # Case A: 429 on main document followed by mobile timeout -> SIN ACCESO, 0 false defects, exit 2
        pa_a, ph_a = run_scenario("doc429_then_timeout")
        self.assertEqual(ph_a.status, "SIN ACCESO")
        self.assertEqual(pa_a.findings, [])
        self.assertEqual(pa_a.browser, {"rate_limited": True})
        self.assertEqual(aud.compute_exit_code(pa_a.findings, [ph_a]), 2)

        # Case C: 404 on own resource + 429 on subresource -> 404 preserved (exit 1) + incomplete coverage
        pa_c, ph_c = run_scenario("404_and_subresource429")
        self.assertEqual(ph_c.status, "SIN ACCESO")
        self.assertTrue(any(f.kind == "defecto probado" and "404" in f.evidence for f in pa_c.findings))
        self.assertTrue(pa_c.browser.get("subresource_rate_limited"))
        self.assertEqual(aud.compute_exit_code(pa_c.findings, [ph_c]), 1)

        # H-02: Playwright launch failure returns structured SIN ACCESO (exit 2) without crashing
        pa_h2, ph_h2 = run_scenario("launch_fail")
        self.assertEqual(ph_h2.status, "SIN ACCESO")
        self.assertIn("Error de infraestructura Playwright", ph_h2.detail)
        self.assertEqual(aud.compute_exit_code(pa_h2.findings, [ph_h2]), 2)

    def test_browser_isolated_windows_cross_429_and_iframe_429(self):
        import types

        class FakeFrame:
            def __init__(self, parent_frame=None):
                self.parent_frame = parent_frame

        class FakeReq:
            def __init__(self, resource_type="document", is_nav=True, parent_frame=None):
                self.resource_type = resource_type
                self._is_nav = is_nav
                self.frame = FakeFrame(parent_frame=parent_frame)

            def is_navigation_request(self):
                return self._is_nav

        class FakeRes:
            def __init__(self, status, url, resource_type="document", is_nav=True, parent_frame=None):
                self.status = status
                self.url = url
                self.request = FakeReq(resource_type=resource_type, is_nav=is_nav, parent_frame=parent_frame)

        def run_case(mode):
            class FakePage:
                def __init__(self, is_mobile=False):
                    self.handlers = {}
                    self.is_mobile = is_mobile

                def on(self, event, fn):
                    self.handlers[event] = fn

                def goto(self, url, **_):
                    if mode == "desk_404_mob_doc429":
                        if not self.is_mobile:
                            self.handlers["response"](FakeRes(404, url + "?own.css", "stylesheet", False))
                            return FakeRes(200, url, "document", True)
                        self.handlers["response"](FakeRes(429, url, "document", True))
                        return FakeRes(429, url, "document", True)
                    if mode == "desk_doc429_mob_404":
                        if not self.is_mobile:
                            self.handlers["response"](FakeRes(429, url, "document", True))
                            return FakeRes(429, url, "document", True)
                        self.handlers["response"](FakeRes(404, url + "?mob.js", "script", False))
                        return FakeRes(200, url, "document", True)
                    if mode == "iframe_429_only":
                        if not self.is_mobile:
                            self.handlers["response"](
                                FakeRes(429, "https://embed.example/frame", "document", True, parent_frame=object())
                            )
                        return FakeRes(200, url, "document", True)
                    if mode == "iframe_429_with_404":
                        if not self.is_mobile:
                            self.handlers["response"](FakeRes(404, url + "?own.js", "script", False))
                            self.handlers["response"](
                                FakeRes(429, "https://embed.example/frame", "document", True, parent_frame=object())
                            )
                        return FakeRes(200, url, "document", True)
                    return FakeRes(200, url, "document", True)

                def wait_for_timeout(self, _):
                    pass

                def evaluate(self, _):
                    return {"overflow": False, "hasMnav": True, "lcp": 450, "cls": 0.0}

                def close(self):
                    pass

            class FakeCtx:
                def __init__(self, is_mobile=False):
                    self.is_mobile = is_mobile

                def add_init_script(self, _):
                    pass

                def new_page(self):
                    return FakePage(self.is_mobile)

                def close(self):
                    pass

            class FakeBrowser:
                def new_context(self, viewport=None):
                    return FakeCtx(is_mobile=(viewport or {}).get("width") == 375)

                def close(self):
                    pass

            class FakePlaywright:
                def __enter__(self):
                    self.chromium = types.SimpleNamespace(launch=Mock(return_value=FakeBrowser()))
                    return self

                def __exit__(self, *args):
                    return False

            fake_mod = types.ModuleType("playwright.sync_api")
            fake_mod.sync_playwright = lambda: FakePlaywright()
            fake_pkg = types.ModuleType("playwright")
            fake_pkg.__spec__ = object()
            fake_pkg.sync_api = fake_mod
            pa = aud.PageAudit("https://nauscopio.blogspot.com/p/cross.html", status_code=200)
            with patch.dict("sys.modules", {"playwright": fake_pkg, "playwright.sync_api": fake_mod}):
                phase = aud.run_browser_checks([pa], delay_sec=0)
            return pa, phase

        # 1. Desktop 404 + Mobile main-document 429 -> 404 preserved (exit 1), phase SIN ACCESO, Markdown uses ND & 429 parcial
        pa1, ph1 = run_case("desk_404_mob_doc429")
        self.assertEqual(ph1.status, "SIN ACCESO")
        self.assertTrue(any(f.kind == "defecto probado" and "own.css" in f.evidence for f in pa1.findings))
        self.assertEqual(aud.compute_exit_code(pa1.findings, [ph1]), 1)
        md1 = aud.render_markdown_report([pa1], [], [], [ph1], "2026-12-15")
        self.assertIn("| https://nauscopio.blogspot.com/p/cross.html (429 parcial) | 0 | 1 | ND | ND | ND | ND |", md1)

        # 2. Reverse order: Desktop main-document 429 + Mobile 404 -> 404 & mobile metrics preserved (exit 1)
        pa2, ph2 = run_case("desk_doc429_mob_404")
        self.assertEqual(ph2.status, "SIN ACCESO")
        self.assertTrue(any(f.kind == "defecto probado" and "mob.js" in f.evidence for f in pa2.findings))
        self.assertEqual(aud.compute_exit_code(pa2.findings, [ph2]), 1)
        md2 = aud.render_markdown_report([pa2], [], [], [ph2], "2026-12-15")
        self.assertIn("| https://nauscopio.blogspot.com/p/cross.html (429 parcial) | 0 | 1 | No | Sí | 450 | 0.0000 |", md2)

        # 3. Iframe 429 alone -> treated as subresource (not main doc), 0 defects, exit 2
        pa3, ph3 = run_case("iframe_429_only")
        self.assertEqual(ph3.status, "SIN ACCESO")
        self.assertEqual(pa3.findings, [])
        self.assertTrue(pa3.browser.get("subresource_rate_limited"))
        self.assertFalse(pa3.browser.get("partial_rate_limited", False))
        self.assertEqual(aud.compute_exit_code(pa3.findings, [ph3]), 2)

        # 4. Iframe 429 + own 404 -> own 404 preserved (exit 1), subresource_rate_limited recorded
        pa4, ph4 = run_case("iframe_429_with_404")
        self.assertEqual(ph4.status, "SIN ACCESO")
        self.assertTrue(any(f.kind == "defecto probado" and "own.js" in f.evidence for f in pa4.findings))
        self.assertTrue(pa4.browser.get("subresource_rate_limited"))
        self.assertEqual(aud.compute_exit_code(pa4.findings, [ph4]), 1)

        # 5. Partial instrumental error with valid mobile metrics preserves metrics and flags ERR parcial
        pa5 = aud.PageAudit("https://nauscopio.blogspot.com/p/partial-err.html", status_code=200)
        pa5.browser = {
            "console_errors": 0,
            "failed_requests": 0,
            "mobile_overflow": False,
            "has_mnav_auto": True,
            "mobile_lcp_ms": 520.0,
            "mobile_cls": 0.0123,
            "error": "Timeout on desktop",
        }
        md5 = aud.render_markdown_report([pa5], [], [], [ph1], "2026-12-15")
        self.assertIn("| https://nauscopio.blogspot.com/p/partial-err.html (ERR parcial) | 0 | 0 | No | Sí | 520 | 0.0123 |", md5)


if __name__ == "__main__":
    unittest.main()
