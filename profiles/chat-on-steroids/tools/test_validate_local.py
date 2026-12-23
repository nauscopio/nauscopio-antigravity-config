"""Pruebas de Antigravity sobre la entrada local, más regresiones propias de CoS."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from functools import partial
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import validate_local as local

PREVIOUS = "c16cd5f0261f1e50acba2273d050dc9690ef0239b150fc7612c3b38d6451241d"


def load_tests(loader, tests, pattern):
    upstream = local.load_source(local.SOURCE, "test_validate_local")
    tests.addTests(loader.loadTestsFromModule(upstream))
    return tests


class LocalIntegration(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write(self, text, name="informe.html"):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def command(self, *args):
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = local.main([str(a) for a in args])
        return code, out.getvalue()

    def test_pair_options_require_second_file(self):
        for flag in ("--pair-numbers", "--strict-pair"):
            self.assertEqual(self.command("a.html", flag)[0], 2)

    def test_no_silent_fallback_for_older_engine(self):
        with patch.object(local, "PAIR_CONTROLS", False):
            for flag in ("--pair-numbers", "--strict-pair"):
                code, output = self.command("a.html", "--pair", "b.html", flag)
                self.assertEqual(code, 2)
                self.assertIn("no admite", output)

    def test_pair_number_cli(self):
        es = self.write('<html lang="es"><p>10 W</p></html>', "es.html")
        en = self.write('<html lang="en"><p>90 W</p></html>', "en.html")
        self.assertEqual(self.command(es, "--pair", en)[0], 0)
        code, output = self.command(es, "--pair", en, "--pair-numbers")
        if local.PAIR_CONTROLS:
            self.assertEqual(code, 1)
            self.assertIn("cifras", output)
        else:
            self.assertEqual(code, 2)
            self.assertIn("no admite", output)

    def test_pair_graph_version_and_locale(self):
        def doc(lang, ver):
            return ('<div id="p52-report" lang="' + lang + '"><h1>Informe</h1>'
                    '<script type="application/ld+json">{"@graph":[{"@type":"TechArticle",'
                    '"inLanguage":"' + lang[:2] + '","version":"' + ver + '"}]}</script></div>')
        es = self.write(doc('es', '2.1'))
        en = self.write(doc('en-GB', '2.0'), 'en.html')
        code, details = self.command(es, '--pair', en)
        self.assertEqual(code, 1)
        self.assertIn('versión distinta', details)
        self.write(doc('en-GB', '2.1'), 'en.html')
        self.assertEqual(self.command(es, '--pair', en)[0], 0)

    def test_pair_missing_or_contradictory_language(self):
        a = self.write('<h1>Informe</h1>')
        b = self.write('<h1>Report</h1>', 'en.html')
        self.assertEqual(self.command(a, '--pair', b)[0], 1)
        self.write('<html lang="en"><div id="p52-report" lang="es"></div></html>')
        self.assertIn('idioma incoherente', self.command(a)[1])

    def test_base_detects_loss_and_allows_additions(self):
        base = self.write('<h1 id="a">A</h1><style>h1{color:red}</style><script>void 0</script>', 'base.html')
        updated = self.write('<h1 id="b">B</h1>')
        code, details = self.command(updated, '--base', base)
        self.assertEqual(code, 1)
        for token in ('IDs ausentes', 'JavaScript', 'style'):
            self.assertIn(token, details)
        self.write(base.read_text(encoding="utf-8") + '<p id="b">B</p>')
        self.assertEqual(self.command(updated, '--base', base)[0], 0)

    def test_base_api_and_blogger_diagnostics(self):
        primary = self.write('<p id="x">Actual</p><script>/* € */ void 0;</script>')
        base = self.write('<p id="x">Anterior</p><script>const s = "€";</script>', 'base.html')
        with patch.object(local.master, 'inspect_html', wraps=local.master.inspect_html) as inspect:
            findings = local.compare_base(primary, base)
        code, output = self.command(primary, '--base', base)
        if hasattr(local.master, 'REG36_SCRIPT'):
            self.assertEqual([call.args[0] for call in inspect.call_args_list], [primary, base])
            self.assertTrue(any("Base no válida: REG-36" in item for item in findings), findings)
            self.assertEqual(code, 1, output)
            self.assertEqual(output.count("AVISO REG-36"), 1, output)
            self.assertEqual(output.count("CONSERVACIÓN: Base no válida: REG-36"), 1, output)
        else:
            self.assertEqual(findings, [])
            self.assertEqual(code, 0, output)

    def test_module_and_other_types_are_checked_without_running(self):
        marker = self.folder / "must-not-exist"
        page = self.write('<script type="application/json">{"list":[]}</script>'
                          '<script type="module">export default 7</script>'
                          '<script>require("fs").writeFileSync(process.env.NAUSCOPIO_TEST_MARKER,"x")</script>')
        # El HTML de prueba no debe exponer la ruta privada del directorio temporal.
        child_env = dict(os.environ, NAUSCOPIO_TEST_MARKER=str(marker))
        with patch.object(local.subprocess, "run", partial(subprocess.run, env=child_env)):
            self.assertEqual(self.command(page, '--check-js')[0], 0)
        self.assertFalse(marker.exists())
        for kind, code in [('module', 'with ({}) {}'), ('text/ecmascript', 'const a = ;')]:
            with self.subTest(kind=kind):
                self.write(f'<script type="{kind}">{code}</script><script>void 0</script>')
                self.assertEqual(self.command(page, '--check-js')[0], 1)

    def test_missing_dependencies_and_timeout(self):
        page = self.write('<script>let a=1</script>')
        with patch.object(local.shutil, 'which', return_value=None):
            self.assertEqual(self.command(page, '--check-js')[0], 2)
            self.assertEqual(self.command(page)[0], 0)
            self.write('<img src="null"><script>void 0</script>')
            self.assertEqual(self.command(page, '--check-js')[0], 1)
        self.write('<script>void 0</script>')
        with patch.object(local.subprocess, 'run', side_effect=subprocess.TimeoutExpired('node', 15)):
            self.assertEqual(self.command(page, '--check-js')[0], 2)
        self.assertEqual(self.command(page, '--base', self.folder / 'missing.html')[0], 2)
        self.assertEqual(self.command(page, '--pair', self.folder / 'missing.html')[0], 2)

    def test_sensitive_values_not_printed(self):
        page = self.write(r'<!-- C:\Users\private-profile\docs\archivo.html -->')
        code, details = self.command(page)
        self.assertEqual(code, 1)
        self.assertIn('GOV-10', details)
        self.assertNotIn('private-profile', details)
        self.write('<a href="#/home/demo/sensitive.docx">Ejemplo</a>')
        code, details = self.command(page)
        self.assertEqual(code, 1)
        self.assertNotIn("sensitive.docx", details)

    def test_absence_of_inline_scripts_is_not_a_js_pass(self):
        page = self.write('<script src="https://example.org/library.js"></script>')
        code, details = self.command(page, '--check-js')
        self.assertEqual(code, 0)
        self.assertIn("NO APLICABLE", details)
        self.assertIn("fuera del análisis: 1", details)
        self.write('<script src=""></script>')
        self.assertEqual(self.command(page)[0], 1)
        self.write('<script src="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets/x.js"></script>')
        self.assertEqual(self.command(page)[0], 1)

    def test_jsonld_parameters_and_invalid_constants(self):
        for payload in ['{bad}', '{"value": NaN}', '{"value": Infinity}']:
            with self.subTest(payload=payload):
                page = self.write('<script type="application/ld+json; charset=utf-8">' + payload + '</script>')
                self.assertEqual(self.command(page)[0], 1)

    def test_empty_metadata_and_svg(self):
        page = self.write('<script type="application/ld+json">  </script>')
        self.assertEqual(self.command(page)[0], 1)
        fig = self.write('<svg xmlns="http://www.w3.org/2000/svg"><path id="a"/></svg>', 'fig.svg')
        self.assertEqual(self.command(fig)[0], 0)
        self.write('<svg><use href="#missing"/></svg>', 'fig.svg')
        self.assertEqual(self.command(fig)[0], 1)
        self.assertEqual(self.command(page, '--pair', fig)[0], 2)

    def test_shared_rules_once_and_two_distinct_images(self):
        for html, tag in [
            ('', 'HTML vacío'),
            ('<script src=""></script>', 'COD-03'),
            ('<html lang="es"><div id="p52-report" lang="en"></div></html>', 'COD-07'),
            ('<script type="application/ld+json">{bad}</script>', 'COD-07'),
            ('<script src="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets/x.js"></script>', 'GOV-04'),
        ]:
            with self.subTest(tag=tag, html=html):
                code, output = self.command(self.write(html))
                self.assertEqual(code, 1)
                self.assertEqual(output.count(tag), 1, output)
        code, output = self.command(self.write('<img><img>'))
        self.assertEqual(code, 1)
        self.assertEqual(output.count('sin atributo alt'), 2)

    def test_versions_reported_once_or_not_applicable(self):
        def document(lang, version):
            return (f'<html lang="{lang}"><script type="application/ld+json">'
                    f'{{"@type":"Article","version":"{version}"}}</script></html>')
        es = self.write(document("es", "2"))
        en = self.write(document("en", "1"), "en.html")
        code, output = self.command(es, "--pair", en)
        self.assertEqual(code, 1)
        self.assertEqual(output.count("TRA-01"), 1)
        self.write('<html lang="es"></html>')
        self.write('<html lang="en"></html>', "en.html")
        code, output = self.command(es, "--pair", en)
        self.assertEqual(code, 0)
        self.assertIn("Versión JSON-LD NO APLICABLE", output)

    def test_invalid_base_cannot_certify_conservation(self):
        current = self.write('<p id="x">x</p>')
        for raw in ["", '<p id="x">', '<script type="application/ld+json">{"x":NaN}</script>']:
            with self.subTest(raw=raw):
                code, output = self.command(current, "--base", self.write(raw, "base.html"))
                self.assertEqual(code, 1)
                self.assertIn("Base no válida", output)
        plain = self.write("<p>sin identificadores</p>", "plain.html")
        self.assertEqual(self.command(current, "--base", plain)[0], 2)

    def test_missing_pair_keeps_individual_findings(self):
        invalid = self.write("<img>")
        code, output = self.command(invalid, "--pair", self.folder / "missing.html")
        self.assertEqual(code, 1)
        self.assertIn("sin atributo alt", output)
        self.assertIn("SIN ACCESO", output)
        self.assertNotIn(str(self.folder), output)

    def test_bad_jsonld_type_has_controlled_diagnostic(self):
        html = '<script type="application/ld+json">{"@type":{"x":1}}</script>'
        code, output = self.command(self.write(html))
        self.assertEqual(code, 1)
        self.assertIn("COD-07", output)
        self.assertNotIn("Traceback", output)
        base = self.write('<p id="x"></p>', "base.html")
        code, output = self.command(self.write(html), "--base", base)
        self.assertEqual(code, 1)
        self.assertEqual(output.count("COD-07"), 1)
        self.assertIn("CONSERVACIÓN", output)

    def test_jsdelivr_attribute_boundaries(self):
        base = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets"
        for suffix in ["", "?ver=1", "#x", "&#47;x.js", "/x.js", "@main/x.js"]:
            with self.subTest(suffix=suffix):
                code, output = self.command(self.write(f'<script src="{base}{suffix}"></script>'))
                self.assertEqual(code, 1)
                self.assertEqual(output.count("GOV-04"), 1)
        encoded = base.replace("cdn.", "cdn&#46;")
        self.assertEqual(self.command(self.write(f'<script src="{encoded}/x.js"></script>'))[0], 1)
        self.assertEqual(self.command(self.write(f'<script src="{base}@{"a"*40}/x.js"></script>'))[0], 0)

    def test_public_checkout_and_explicit_master(self):
        bundled = self.folder / "checkout" / "examples" / "nauscopio" / "tools"
        bundled.mkdir(parents=True)
        (bundled / "validate_local.py").write_text("# public master", encoding="utf-8")
        explicit = self.folder / "explicit"
        with patch.object(local, "BUNDLED_MASTER", bundled):
            with patch.object(os, "environ", {}):
                self.assertEqual(local.source_directory(), bundled)
            with patch.object(os, "environ", dict(os.environ, NAUSCOPIO_MASTER=str(explicit))):
                self.assertEqual(local.source_directory(), explicit.resolve() / "tools")

    def test_bad_snapshot_and_self_reference(self):
        fake = self.folder / "docs" / "candidatos"
        fake.mkdir(parents=True)
        for filename in local.SNAPSHOT:
            (fake / filename).write_bytes(b"# wrong bytes")
        with patch.object(local, "BACKUP", fake):
            with self.assertRaises(OSError):
                local.load_source(fake, "validate_local")
        with patch.object(os, "environ", dict(os.environ, NAUSCOPIO_MASTER=str(local.ROOT))):
            with self.assertRaises(OSError):
                local.source_directory()

    def test_faulty_base_still_reports_missing_ids(self):
        old = self.write('<p id="before"></p><a target="_blank" href="a">A</a>', "base.html")
        code, output = self.command(self.write('<p id="after"></p>'), "--base", old)
        self.assertEqual(code, 1)
        self.assertIn("CNT-06", output)
        self.assertIn("IDs ausentes", output)

    def test_base_preserves_exact_multiplicity(self):
        cur = self.write('<p id="now">actual</p>')
        for html, marker, count in [
            ("", "HTML vacío", 1),
            ('<p id="old">', "sin cerrar", 1),
            ("<img><img>", "sin atributo alt", 2),
            ('<script src="https://cdn&#46;jsdelivr.net/gh/nauscopio/nauscopio-assets/x.js"></script>', "GOV-04", 1),
        ]:
            with self.subTest(html=html):
                code, output = self.command(cur, "--base", self.write(html, "before.html"))
                self.assertEqual(code, 1)
                self.assertEqual(output.count(marker), count, output)
                if 'old' in html:
                    self.assertEqual(output.count("IDs ausentes"), 1)

    def test_missing_or_unreadable_pair_checks_script_once(self):
        main = self.write('<img><script>void 0</script>')
        for name in ("missing.html", "invalid.html"):
            with self.subTest(name=name):
                other = self.folder / name
                if name == "invalid.html":
                    other.write_bytes(b"\xff")
                with patch.object(local.master, "check_js_syntax", wraps=local.master.check_js_syntax) as check:
                    code, output = self.command(main, "--pair", other, "--check-js")
                self.assertEqual(code, 1)
                self.assertEqual(check.call_count, 1)
                self.assertEqual(output.count("sin atributo alt"), 1)
                self.assertEqual(output.count("Bloques de JS embebido"), 1)
                self.assertIn(name, output)
                self.assertIn("cotejo incompleto", output)
                self.assertNotIn(str(self.folder), output)

    def test_unknown_encoding_continues_to_next_file(self):
        for suffix in ("xml", "svg"):
            with self.subTest(suffix=suffix):
                bad = self.write('<?xml version="1.0" encoding="NAUSCOPIO-X"?><svg/>', "mal." + suffix)
                code, output = self.command(bad, self.write("<img>"))
                self.assertEqual(code, 1)
                self.assertIn(bad.name + ": COD-03", output)
                self.assertIn("sin atributo alt", output)
                self.assertNotIn(str(self.folder), output)
                self.assertNotIn("Traceback", output)

    def test_pair_counts_jsdelivr_per_file(self):
        url = "https://cdn&#46;jsdelivr.net/gh/nauscopio/nauscopio-assets"
        def doc(lang, ending):
            return f'<html lang="{lang}"><script src="{url}{ending}"></script></html>'
        es = self.write(doc("es", "&#47;ejemplo.js"), "es.html")
        en = self.write(doc("en", "?v=1"), "en.html")
        code, output = self.command(es, "--pair", en)
        self.assertEqual(code, 1)
        self.assertEqual(output.count("GOV-04"), 2, output)
        for name in ("es.html", "en.html"):
            self.assertEqual(output.count(name + ": GOV-04"), 1)

    def test_deep_json_is_incomplete_and_later_files_are_checked(self):
        # La profundidad puede superar el límite de Python incluso en JSON válido.
        deep = "[" * 1500 + "1" + "]" * 1500
        doc = self.write(f'<script type="application/ld+json">{deep}</script>', "deep.html")
        code, output = self.command(doc)
        self.assertEqual(code, 2)
        self.assertIn("SIN ACCESO", output)
        self.assertNotIn("Traceback", output)
        code, output = self.command(doc, self.write("<img>"))
        self.assertEqual(code, 1)
        self.assertIn("sin atributo alt", output)
        self.assertIn("SIN ACCESO", output)

    def test_internal_lookup_error_is_not_an_xml_diagnosis(self):
        with patch.object(local.master, "validate", side_effect=KeyError("privado")):
            code, output = self.command(self.write("<p>control</p>"))
        self.assertEqual(code, 2)
        self.assertIn("SIN ACCESO", output)
        self.assertNotIn("privado", output)
        self.assertNotIn("COD-03", output)

    def test_deep_pair_runs_javascript_once_and_keeps_base(self):
        primary = self.write('<script>void 0</script>')
        base = self.write('<p id="before">Anterior</p>', "base.html")
        deep = "[" * 1500 + "1" + "]" * 1500
        other = self.write(f'<script type="application/ld+json">{deep}</script>', "deep.html")
        # El maestro puede llamar al comprobador con cero bloques. Contar procesos reales.
        with patch.object(local.subprocess, "run", wraps=subprocess.run) as check:
            code, output = self.command(primary, "--pair", other, "--base", base, "--check-js")
        self.assertEqual(code, 1)
        self.assertEqual(check.call_count, 1)
        self.assertEqual(output.count("Bloques de JS embebido"), 1)
        self.assertIn("cotejo incompleto", output)
        self.assertIn("IDs ausentes", output)

    def test_pair_incomplete_jsonld_keeps_structure(self):
        deep = "[" * 1500 + "1" + "]" * 1500
        def doc(lang, ident, payload):
            return (f'<html lang="{lang}"><p id="{ident}"></p>'
                    f'<script type="application/ld+json">{payload}</script></html>')
        es = self.write(doc("es", "x", '{"@type":"Article","version":"1"}'))
        for ident, expected in (("x", 2), ("y", 1)):
            with self.subTest(ident=ident):
                en = self.write(doc("en", ident, deep), "en.html")
                code, output = self.command(es, "--pair", en)
                # En 0bfd397 la excepción interrumpe la lectura antes de recuperar los IDs.
                legacy = local.master.source_sha256 == PREVIOUS
                self.assertEqual(code, 2 if legacy else expected, output)
                self.assertIn("cotejo incompleto", output)
                self.assertNotIn("versión distinta", output)
                self.assertNotIn("Versión JSON-LD NO APLICABLE", output)
                if ident == "y" and not legacy:
                    self.assertIn("IDs solo", output)

    def test_incomplete_base_retains_exit_code(self):
        cur = self.write('<p id="x">Ahora</p>')
        deep = "[" * 1500 + "1" + "]" * 1500
        for ident, expected in (("x", 2), ("y", 1)):
            if ident == "y" and local.master.source_sha256 == PREVIOUS:
                continue  # El motor antiguo no llega a devolver los identificadores.
            with self.subTest(ident=ident):
                base = self.write(f'<p id="{ident}"></p><script type="application/ld+json">{deep}</script>',
                                  "base.html")
                code, output = self.command(cur, "--base", base)
                self.assertEqual(code, expected, output)
                self.assertIn("SIN ACCESO", output)
                if ident == "y":
                    self.assertIn("IDs ausentes", output)

    def test_composite_asset_attributes(self):
        host = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets"
        good = host + "@" + "a" * 40 + "/ok.png"
        cases = [
            (f'<div style="background-image:url({host}/x.png)"></div>', 1),
            (f'<div style="background:url(&quot;{good}&quot;)"></div>', 0),
            (f'<img alt="" src="x" srcset="x.png 1x, {host}/y.png 2x">', 1),
            (f'<img alt="" src="x" srcset="x.png 1x,{host}/y.png 2x">', 1),
            (f'<img alt="" src="x" srcset="x.png 320w,{host}/y.png 640w">', 1),
            (f'<img alt="" src="x" srcset="data:image/png,abc 1x, {good} 2x">', 0),
            (f'<img alt="" src="x" srcset="{host}/x.png 1x, {host}/y.png 2x">', 2),
            (f'<img alt="" src="x" srcset="{good} 1x, {good} 2x">', 0),
            (f'<img alt="" src="x" srcset="{good} 1x, {host}/y.png 2x">', 1),
        ]
        for html, count in cases:
            with self.subTest(html=html):
                code, output = self.command(self.write(html))
                self.assertEqual(output.count("GOV-04"), count, output)
                self.assertEqual(code, int(count > 0), output)

    def test_xml_literal_and_style(self):
        prefix = '<?xml version="1.0" encoding="UTF-8"?><root xmlns:expr="urn:expr">'
        url = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets"
        for ref, count in [("/a.js", 2), ("@" + "a" * 40 + "/a.js", 0)]:
            xml = (prefix + f'<script expr:src="&quot;{url}{ref}&quot;"/>'
                   f'<box style="background:url({url}{ref})"/></root>')
            code, output = self.command(self.write(xml, "demo.xml"))
            self.assertEqual(output.count("GOV-04"), count, output)
            self.assertEqual(code, int(count > 0), output)

    def test_port_in_cdn_address(self):
        url = "https://cdn.jsdelivr.net:443/gh/nauscopio/nauscopio-assets"
        for ref, expected in [("/x.js", 1), ("@" + "a" * 40 + "/x.js", 0)]:
            code, output = self.command(self.write(f'<script src="{url}{ref}"></script>'))
            self.assertEqual(code, expected, output)
            self.assertEqual(output.count("GOV-04"), expected, output)

    def test_unreadable_metadata_is_not_a_lost_language(self):
        def page(depth):
            article = '{"@type":"Article","inLanguage":"es"}'
            graph = "[" * depth + article + "]" * depth
            return ('<p id="x"></p><script type="application/ld+json">'
                    '{"@graph":' + graph + '}</script>')
        base = self.write(page(1), "anterior.html")
        cur = self.write(page(1500))
        code, output = self.command(cur, "--base", base)
        self.assertEqual(code, 2, output)
        self.assertIn("SIN ACCESO", output)
        self.assertNotIn("desapareció el idioma", output)

    def test_preload_imagesrcset_complements_the_master(self):
        url = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets"
        good = url + "@" + "a" * 40 + "/valid.png"
        for urls, count in [(f"x.png 1x, {url}/b.png 2x", 1),
                            (f"{url}/a.png 1x, {url}/b.png 2x", 2),
                            (f"{good} 1x, {good} 2x", 0)]:
            with self.subTest(urls=urls):
                html = f'<link rel="preload" as="image" imagesrcset="{urls}">'
                code, output = self.command(self.write(html))
                self.assertEqual(output.count("GOV-04"), count, output)
                self.assertEqual(code, int(count > 0), output)

    def test_pair_and_base_keep_one_warning_for_each_composite_url(self):
        url = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets/p.png"
        def html(lang):
            return f'<html lang="{lang}"><p id="x" style="background:url({url})"></p></html>'
        main = self.write(html("es"))
        other = self.write(html("en"), "en.html")
        base = self.write(html("es"), "anterior.html")
        code, out = self.command(main, "--pair", other, "--base", base)
        self.assertEqual(code, 1)
        self.assertEqual(out.count("GOV-04"), 3, out)

    def test_incomplete_language_not_reported_twice(self):
        item = '{"@type":"Article","inLanguage":"es"}'
        def doc(depth):
            graph = "[" * depth + item + "]" * depth
            return '<p id="x"></p><script type="application/ld+json">{"@graph":' + graph + '}</script>'
        code, out = self.command(self.write(doc(1500)), "--base", self.write(doc(1), "old.html"))
        self.assertEqual(code, 2)
        self.assertEqual(out.count("CONSERVACIÓN:"), 1, out)
        self.assertNotIn("desapareció el idioma", out)
