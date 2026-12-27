from contextlib import redirect_stderr, redirect_stdout
from functools import partial
from io import StringIO
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from tools import validate_local as vl
from tools.validate_local import compare_base, compare_pair, css_delimiters, main, validate


class DocumentPairTests(unittest.TestCase):
    @staticmethod
    def page(lang, body):
        return (f'<article id="p52-report" lang="{lang}">\n'
                '<header><span class="badge">V2.1</span></header>\n'
                '<script type="application/ld+json">{"@type":"TechArticle","version":"2.1"}</script>\n'
                f'{body}\n<footer>V2.1</footer></article>')

    def diff(self, es, en, **options):
        with patch.object(Path, "read_text", side_effect=[es, en]) as read:
            fa, fb, fp = compare_pair(Path("es.html"), Path("en.html"), **options)
            self.assertEqual(read.call_count, 2)
            self.assertEqual((fa, fb), ([], []))
            return "\n".join(fp)

    def test_numbers_without_body(self):
        for body in ("<span>{} W</span>", "{} W", "<span>{}</span> W",
                     "<span>{} W</span><p>7 W</p><span>3 W</span>"):
            with self.subTest(body=body):
                es = '<html lang="es">' + body.format(10) + '</html>'
                en = '<html lang="en">' + body.format(10) + '</html>'
                self.assertEqual(self.diff(es, en, pair_numbers=True), "")
                self.assertIn("cifras/unidades", self.diff(es, en.replace("10", "90"), pair_numbers=True))
                self.assertNotIn("cifras/unidades", self.diff(es, en.replace("10", "90")))
                self.assertIn("cifras/unidades", self.diff(es, en.replace("10", "90"), strict_pair=True))

    def test_numbers_outside_blocks_ignore_non_content(self):
        def doc(lang, number):
            return (f'<html lang="{lang}"><head><title>{number}</title></head>'
                    f'<template>{number} W</template><style>p {{ width: {number}px }}</style>'
                    '<span>10 W</span></html>')
        self.assertEqual(self.diff(doc("es", 10), doc("en", 90), pair_numbers=True), "")

    def test_optional_body_preserves_numeric_order(self):
        def doc(lang, explicit, content):
            if explicit:
                content = f"<body>{content}</body>"
            return f'<html lang="{lang}">{content}</html>'

        for explicit in (True, False):
            for content in ("<span>10 W</span><p>7 W</p>",
                            "<span>10</span> W<p>7 W</p>3 W",
                            "10 W<section><p>7 W</p></section>3 W"):
                with self.subTest(explicit=explicit, content=content):
                    es = doc("es", explicit, content)
                    en = doc("en", not explicit, content)
                    self.assertEqual(self.diff(es, en, pair_numbers=True), "")
                    for changed in (content.replace("10", "90"), content.replace("7 W", "7 V"),
                                    content.replace("10", "7").replace("<p>7", "<p>10")):
                        other = doc("en", not explicit, changed)
                        self.assertIn("cifras/unidades", self.diff(es, other, pair_numbers=True))
                        self.assertEqual(self.diff(es, other), "")

    def test_optional_body_strict_formula_and_numbers(self):
        def doc(lang, explicit, formula):
            text = ('<header>V2.1</header>' + formula + '<p>7 W</p>3 W<footer>V2.1</footer>')
            head = '<head><script type="application/ld+json">{"@type":"TechArticle","version":"2.1"}</script></head>'
            if explicit:
                text = f"<body>{text}</body>"
            return f'<html lang="{lang}">{head}{text}</html>'

        for explicit in (True, False):
            es = doc("es", explicit, "x = 10 + 2")
            en = doc("en", not explicit, "x = 10 + 2")
            with self.subTest(explicit=explicit):
                self.assertEqual(self.diff(es, en, strict_pair=True), "")
                self.assertIn("fórmula", self.diff(es, en.replace("10 +", "10 *"), strict_pair=True))
                self.assertIn("cifras/unidades", self.diff(es, en.replace("3 W", "4 W"), strict_pair=True))

    def test_optional_body_svg_title_is_content(self):
        def doc(lang, explicit, title, power):
            svg = f"<svg><title>{power} W</title></svg>"
            if explicit:
                svg = f"<body>{svg}</body>"
            return f'<html lang="{lang}"><head><title>{title} W</title></head>{svg}</html>'

        for left in (True, False):
            for right in (True, False):
                with self.subTest(left=left, right=right):
                    es = doc("es", left, 1, 10)
                    en = doc("en", right, 2, 10)
                    changed = doc("en", right, 2, 90)
                    self.assertEqual(self.diff(es, en, pair_numbers=True), "")
                    self.assertIn("cifras/unidades", self.diff(es, changed, pair_numbers=True))
                    self.assertIn("cifras/unidades", self.diff(es, changed, strict_pair=True))

    def test_linebreak_and_header_numbers(self):
        for shape in ('<p>5 W<br>{} W</p>', '<p>5 W<br/>{} W</p>',
                      '<header><p>{} W</p></header>', '<footer>{} W</footer>',
                      '<header>V2.1<strong> {} W</strong></header>'):
            for mode in ('pair_numbers', 'strict_pair'):
                with self.subTest(shape=shape, mode=mode):
                    a = self.page('es', shape.format(10))
                    b = self.page('en', shape.format(10))
                    self.assertEqual(self.diff(a, b, **{mode: True}), '')
                    self.assertIn('cifras/unidades', self.diff(
                        a, b.replace('10 W', '90 W'), **{mode: True}))

    def test_versions_in_regions(self):
        es, en = self.page('es', ''), self.page('en', '')
        wrapped = en.replace('<footer>V2.1', '<footer><span class="badge">V2.1</span>')
        self.assertEqual(self.diff(es, wrapped, strict_pair=True), '')
        self.assertIn('cabecera', self.diff(es, wrapped.replace(
            '<header>', '<header hidden>'), strict_pair=True))
        for hidden in ('hidden', 'hidden="false"', 'style="DISPLAY: none !important"',
                       'style="color:red; visibility: hidden;"'):
            with self.subTest(hidden=hidden):
                self.assertIn('falta versión de cabecera', self.diff(es, en.replace(
                    '<header>', f'<header {hidden}>'), strict_pair=True))
                self.assertIn('falta versión de pie', self.diff(es, wrapped.replace(
                    '<footer><span', f'<footer><span {hidden}'), strict_pair=True))
        self.assertEqual(self.diff(es.replace('</header>', '<p>10 W</p></header>'),
                                   en.replace('</header>', '<p>10 W</p></header>'), strict_pair=True), '')

    def test_version_language_suffix(self):
        ca = self.page('ca', '').replace('2.1', '2.1-CA')
        self.assertEqual(self.diff(self.page('es', '').replace('2.1', '2.1-CA'),
                                   ca, strict_pair=True), '')
        self.assertIn('versión de pie', self.diff(self.page('es', ''), ca.replace(
            '<footer>V2.1-CA', '<footer>V2.1'), strict_pair=True))

    def test_mathml_semantics(self):
        formula = '<math><msup><mi>x</mi><mn>2</mn></msup></math>'
        es = self.page('es', formula)
        for changed in (formula.replace('msup', 'msub'), formula.replace('msup', 'mfrac'),
                        formula.replace('<mi>x</mi><mn>2', '<mi>x2</mi><mn>')):
            with self.subTest(changed=changed):
                self.assertIn('fórmula', self.diff(es, self.page('en', changed), strict_pair=True))

    def test_nested_cell_empty(self):
        for tag in ('td', 'th'):
            cell = f'<table><tr><{tag}><div><b>X</b></div></{tag}></tr></table>'
            self.assertIn('tabla', self.diff(self.page('es', cell),
                          self.page('en', cell.replace('X', ' ')), strict_pair=True))
            self.assertEqual(self.diff(self.page('es', cell),
                             self.page('en', cell.replace('X', 'Y')), strict_pair=True), '')

    def test_bibliography_links(self):
        for role in ('doc-biblioentry', 'doc-biblioref', 'doc-bibliography'):
            a = f'<div role="{role}"><span><a href="a">A</a></span></div>'
            self.assertIn('bibliografía', self.diff(self.page('es', a),
                          self.page('en', a.replace('href="a"', 'href="b"')), strict_pair=True))
        standalone = '<a role="doc-biblioentry" href="a">A</a>'
        self.assertIn('bibliografía', self.diff(self.page('es', standalone),
                      self.page('en', standalone.replace('href="a"', 'href="b"')), strict_pair=True))

    def test_decades_and_units(self):
        self.assertEqual(list(vl._quantities('the 1920s', 'en')), [('1920', 'decade')])
        self.assertEqual(list(vl._quantities('1920 s', 'en')), [('1920', 's')])
        self.assertEqual(list(vl._quantities('10s', 'en')), [('10', 's')])
        es = self.page('es', '<p>En 1928 y 1936, los años veinte.</p>')
        en = self.page('en', '<p>In 1928, the 1920s and 1936.</p>')
        self.assertEqual(self.diff(es, en, strict_pair=True), '')
        self.assertIn('cifras', self.diff(es, en.replace('1920s', '1930s'), strict_pair=True))
        for apostrophe in ("'", "’"):
            es = self.page('es', '<p>Los resultados de 2025 se ofrecen.</p>')
            ca = self.page('ca', f'<p>Els resultats de 2025 s{apostrophe}ofereixen.</p>')
            self.assertEqual(self.diff(es, ca, strict_pair=True), '')
            self.assertIn('cifras', self.diff(es, ca.replace('2025', '2026'), strict_pair=True))

    def test_amount_date_and_order(self):
        es = self.page('es', '<p>En 2027, 247.015 millones de euros, un 7,2 % más que en 2026.</p>')
        en = self.page('en', '<p>€247,015 million in 2027, up 7.2% from 2026.</p>')
        self.assertEqual(self.diff(es, en, strict_pair=True), '')
        for a, b in [('2027', '2028'), ('247,015', '247,105'), (' million', ''), ('€', '$')]:
            self.assertIn('cifras', self.diff(es, en.replace(a, b), pair_numbers=True))
        self.assertEqual(self.diff(self.page('es', '<p>29,24 millones de toneladas</p>'),
                         self.page('ca', '<p>29,24 milions de tones</p>'), strict_pair=True), '')
        for x, y in (('10 W 20 W', '20 W 10 W'), ('2020 2021', '2021 2020'),
                     ('€10 y €20', '€20 and €10'), ('10 €', '10 millones de euros')):
            self.assertIn('cifras', self.diff(self.page('es', '<p>'+x+'</p>'),
                          self.page('en', '<p>'+y+'</p>'), pair_numbers=True))

    def test_section_labels(self):
        es = self.page('es', '<li>3.10. Pensiones</li>')
        en = self.page('en', '<li>3.10. Pensions</li>')
        self.assertEqual(self.diff(es, en, strict_pair=True), '')
        self.assertIn('cifras', self.diff(es, en.replace('3.10.', '3.1.'), strict_pair=True))

    def test_formula_descendants(self):
        for wrapper in ('<div class="formula"><p>{}</p></div>',
                        '<p>z = alpha beta {} gamma</p>'):
            a = self.page('es', wrapper.format('x + y'))
            b = self.page('en', wrapper.format('x - y'))
            self.assertIn('fórmula', self.diff(a, b, strict_pair=True))

    def test_hidden_panel_numbers(self):
        for hidden in ('hidden', 'style="display:none"'):
            panel = f'<div {hidden}><p>10 W</p></div>'
            for mode in ('strict_pair', 'pair_numbers'):
                self.assertIn('cifras', self.diff(self.page('es', panel),
                              self.page('en', panel.replace('10 W', '90 W')), **{mode: True}))

    def test_header_voltage(self):
        shape = '<header>5 V 10 W</header>'
        self.assertIn('cifras', self.diff(self.page('es', shape),
                      self.page('en', shape.replace('10 W', '90 W')), strict_pair=True))

    def test_question_heading(self):
        a = self.page('es', '<h2>5.5. ¿Existe una solución?</h2>')
        b = self.page('en', '<h2>5.5. Is there a solution?</h2>')
        self.assertEqual(self.diff(a, b, strict_pair=True), '')
        self.assertIn('cifras', self.diff(a, b.replace('5.5.', '5.6.'), strict_pair=True))

    def test_seconds_and_translated_decades(self):
        for a in ('<table><tr><td>1200s</td></tr></table>', '<p>t=1200s</p>'):
            self.assertEqual(self.diff(self.page('es', a), self.page('en', a), strict_pair=True), '')
        es = self.page('es', '<p>En 1928 y 1936, los años veinte.</p>')
        ca = self.page('ca', '<p>El 1928 i el 1936, els anys vint.</p>')
        en = self.page('en', '<p>In 1928 and 1936, the twenties.</p>')
        for other in (ca, en):
            self.assertEqual(self.diff(es, other, strict_pair=True), '')

    def test_scale_currency(self):
        for currency in ('euros', '€', 'EUR'):
            es = self.page('es', f'<p>10 millones de {currency}</p>')
            for amount in ('10 million EUR', '€10 million', '10 million euros'):
                self.assertEqual(self.diff(es, self.page('en', f'<p>{amount}</p>'), strict_pair=True), '')
            self.assertIn('cifras', self.diff(es, self.page('en', '<p>10 million USD</p>'), pair_numbers=True))

    def test_translated_explanation(self):
        es = self.page('es', '<div>España=100 · atribuido a TYP</div>'
                       '<p>RFDB = Renta primaria + prestaciones − impuestos. Ejemplo de renta.</p>')
        ca = self.page('ca', '<div>Espanya=100 · atribuït a TYP</div>'
                       '<p>RFDB = Renda primària + prestacions − impostos. Exemple de renda.</p>')
        self.assertEqual(self.diff(es, ca, strict_pair=True), '')
        self.assertIn('fórmula', self.diff(es, ca.replace('−', '+'), strict_pair=True))
        self.assertIn('cifras', self.diff(es, ca.replace('100', '90'), pair_numbers=True))

    def test_expression_before_prose(self):
        es = self.page('es', '<p>P = V × I, donde figura el voltaje.</p>')
        en = self.page('en', '<p>P = V × I, where voltage appears.</p>')
        self.assertEqual(self.diff(es, en, strict_pair=True), '')
        self.assertIn('fórmula', self.diff(es, en.replace('× I', '× J'), strict_pair=True))

    def test_formula_argument_separator(self):
        for expr in ('max(V, I)', 'min(A, max(V, I))', 'F[V, I]', 'F{V, I}'):
            a = self.page('es', f'<p>P = {expr}, donde figura el voltaje.</p>')
            b = self.page('en', f'<p>P = {expr}, where voltage appears.</p>')
            self.assertEqual(self.diff(a, b, strict_pair=True), '')
            self.assertIn('fórmula', self.diff(a, b.replace(', I', ', J'), strict_pair=True))

    def test_document_changes(self):
        cases = [
            ("estructura", "<section><p>A</p></section>", "<section></section>"),
            ("estructura", "<details><summary>A</summary></details>", ""),
            ("tabla", "<table><tr><th>A</th></tr></table>", "<table><tr><td>A</td></tr></table>"),
            ("tabla", '<table><tr><td colspan="2">A</td></tr></table>', "<table><tr><td>A</td></tr></table>"),
            ("tabla", "<table><tr><td>A</td></tr></table>", "<table><tr><td></td></tr></table>"),
            ("cifras/unidades", "<p>10 W</p>", "<p>90 W</p>"),
            ("cifras/unidades", "<p>10 mW</p>", "<p>10 W</p>"),
            ("cifras/unidades", "<p>10 km/h</p>", "<p>10 km/s</p>"),
            ("cifras/unidades", "<p>10 m²</p>", "<p>10 m³</p>"),
            ("cifras/unidades", "<p>1e-3</p>", "<p>1e+3</p>"),
            ("cifras/unidades", "<p>−10 %</p>", "<p>10%</p>"),
            ("cifras/unidades", "<tr><td>1</td><td>2</td></tr>", "<tr><td>2</td><td>1</td></tr>"),
            ("geometría SVG", '<svg><path d="M1 2"/></svg>', '<svg><path d="M1 3"/></svg>'),
            ("geometría SVG", '<svg viewBox="0 0 1 1"></svg>', '<svg viewBox="0 0 2 2"></svg>'),
            ("fórmula", '<span class="formula">a+b</span>', '<span class="formula">a-b</span>'),
            ("fórmula", "<p>P = V / I</p>", "<p>P = V × I</p>"),
            ("bibliografía", '<div id="refs"><a href="a">A</a></div>', '<div id="refs"><a href="b">B</a></div>'),
            ("cita", '<a href="#a">A</a><i id="a"></i><i id="b"></i>',
             '<a href="#b">B</a><i id="a"></i><i id="b"></i>'),
        ]
        for kind, a, b in cases:
            with self.subTest(a=a):
                es, en = self.page("es", a), self.page("en", b)
                self.assertEqual(self.diff(es, en), "")
                result = self.diff(es, en, strict_pair=True)
                self.assertIn(kind, result)
                self.assertIn("es.html L4", result)

    def test_localization(self):
        es = self.page("es", '<p>Coste 1.234,50 € y 12\u202f345,6 %</p><p>P = 0,5 × V</p>')
        en = self.page("en-GB", '<p>Cost €1,234.5 and 12,345.6%</p><p>P=0.5×V</p>')
        self.assertEqual(self.diff(es, en, strict_pair=True), "")

    def test_versions(self):
        es, en = self.page("es", ""), self.page("en", "")
        for marker in ('class="badge">', '<footer>'):
            with self.subTest(marker=marker):
                bad = en.replace(marker + "V2.1", marker + "V2.2")
                self.assertIn("versión", self.diff(es, bad, strict_pair=True))
        def no_version(page):
            return page.replace(',"version":"2.1"', '')

        self.assertIn("falta versión", self.diff(no_version(es), no_version(en), strict_pair=True))
        for marker in ('<header><span class="badge">V2.1</span></header>', '<footer>V2.1</footer>'):
            self.assertIn("falta versión", self.diff(es, en.replace(marker, ""), strict_pair=True))

    def test_numeric_scope(self):
        es = '<article id="p52-report" lang="es"><p>Nota</p><p>12,5 µV</p></article>'
        en = '<article id="p52-report" lang="en"><p>12.50 μV</p></article>'
        self.assertEqual(self.diff(es, en, pair_numbers=True), "")
        self.assertIn("cifras/unidades", self.diff(es, en.replace("12.50", "12.51"), pair_numbers=True))

    def test_incomplete_pair(self):
        with patch.object(Path, "read_text", side_effect=[self.page("es", ""), FileNotFoundError()]), \
                redirect_stderr(StringIO()), redirect_stdout(StringIO()):
            self.assertEqual(main(["a.html", "--pair", "b.html", "--strict-pair"]), 2)

    def test_options(self):
        with redirect_stderr(StringIO()), redirect_stdout(StringIO()):
            for flag in ("--strict-pair", "--pair-numbers"):
                self.assertEqual(main(["a.html", flag]), 2)
            es = '<html lang="es"><p>10 W</p></html>'
            for value, expected in ((10, 0), (90, 1)):
                en = f'<html lang="en"><p>{value} W</p></html>'
                with patch.object(Path, "read_text", side_effect=[es, en]):
                    self.assertEqual(main(["a.html", "--pair", "b.html", "--pair-numbers"]), expected)
            with patch.object(Path, "read_text", side_effect=[self.page("es", ""), self.page("en", ""), self.page("es", "")]):
                self.assertEqual(main(["a.html", "--pair", "b.html", "--strict-pair", "--base", "old.html"]), 0)


class ValidateLocalTests(unittest.TestCase):
    def test_private_paths_scan_distinct_representations(self):
        for text, scans in (("<p>Texto</p>", 1), ("A & B", 1), ("A &amp; B", 2)):
            with self.subTest(text=text), patch.object(vl, "PRIVATE_PATH", wraps=vl.PRIVATE_PATH) as pattern:
                self.assertFalse(vl.private_path_present(text))
                self.assertEqual(pattern.search.call_count, scans)
        # Una ruta puede aparecer solo antes o solo después de decodificar.
        self.assertTrue(vl.private_path_present("&#65;/home/demo/file"))
        self.assertTrue(vl.private_path_present("&#47;home/demo/file"))

    def _write_and_validate(self, filename, content):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / filename
            path.write_text(content, encoding="utf-8")
            return validate(path)

    def test_html_limpio_sin_hallazgos(self):
        html = """<!doctype html>
<html lang="es">
<head>
  <script type="application/ld+json">{"@context":"https://schema.org","@type":"TechArticle"}</script>
</head>
<body>
  <h1 id="inicio">Informe</h1>
  <a href="#inicio">Volver</a>
  <a href="https://ejemplo.org" target="_blank" rel="noopener">Fuente</a>
  <img src="foto.png" alt="">
  <p>En todo caso, el resultado es claro.</p>
  <svg viewBox="0 0 10 10"><rect id="r1" width="10" height="10"/></svg>
</body>
</html>"""
        self.assertEqual(self._write_and_validate("ok.html", html), [])

    def test_checks_originales_svg_y_xml(self):
        html = '<svg height="auto"><use href="#missing"/><rect id="dup"/><rect id="dup"/></svg>'
        findings = self._write_and_validate("svg.html", html)
        self.assertTrue(any("REG-03" in f for f in findings))
        self.assertTrue(any("REG-22: ID SVG duplicado: dup" in f for f in findings))
        self.assertTrue(any("REG-22: referencia SVG sin destino: #missing" in f for f in findings))

        xml_ok_url = "<?xml version='1.0'?><root><script>const u = 'https://a.es';</script></root>"
        self.assertEqual(self._write_and_validate("tema_ok.xml", xml_ok_url), [])

        xml_bad = "\n<?xml version='1.0'?><root/>"
        with self.assertRaises(Exception):
            self._write_and_validate("tema_bad.xml", xml_bad)

    def test_xml_comentario_linea_en_script(self):
        xml = "<?xml version='1.0'?><root><script>var x = 1; // comentario</script></root>"
        findings = self._write_and_validate("tema.xml", xml)
        self.assertTrue(any("GOV-04/REG-09" in f for f in findings))

    def test_jsdelivr_sin_sha(self):
        html = '<script src="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets@main/initP52.js"></script>'
        findings = self._write_and_validate("cdn.html", html)
        self.assertTrue(any("GOV-04: URL jsDelivr" in f for f in findings))

    def test_imagenes_invalidas_y_sin_alt(self):
        html = '<img src="null"><img src="ok.png">'
        findings = self._write_and_validate("img.html", html)
        self.assertTrue(any("<img> sin src válido" in f for f in findings))
        self.assertTrue(any("<img> sin atributo alt" in f for f in findings))

    def test_ancla_rota(self):
        html = '<a href="#no-existe">Ir</a>'
        findings = self._write_and_validate("anchor.html", html)
        self.assertTrue(any("ancla interna sin destino: #no-existe" in f for f in findings))

    def test_json_ld_invalido(self):
        html = '<script type="application/ld+json">{bad json}</script>'
        findings = self._write_and_validate("ld.html", html)
        self.assertTrue(any("COD-07: JSON-LD inválido" in f for f in findings))

    def test_notas_internas_en_texto_visible(self):
        html = '<p>Revisar [[dato]] y TODO antes de publicar.</p><!-- TODO ignorado -->'
        findings = self._write_and_validate("notes.html", html)
        self.assertEqual(len(findings), 1)
        self.assertIn("CNT-01: posible nota interna", findings[0])

    def test_enlaces_noopener_y_utm(self):
        html = '<a href="https://ejemplo.org/?utm_source=x" target="_blank">Link</a>'
        findings = self._write_and_validate("links.html", html)
        self.assertTrue(any('rel="noopener"' in f for f in findings))
        self.assertTrue(any("parámetro promocional" in f for f in findings))

    def test_embargo_con_doble_guion(self):
        html = '<!-- DESCOMENTAR AL PUBLICAR -- borrador -->'
        findings = self._write_and_validate("embargo.html", html)
        self.assertTrue(any("GOV-04: bloque de embargo" in f for f in findings))

    def test_jsdelivr_nauscopio_sha(self):
        bad = '<script src="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets@v7.9/initP52.js"></script>'
        findings_bad = self._write_and_validate("bad_sha.html", bad)
        self.assertTrue(any("sin SHA de 40 caracteres" in f for f in findings_bad))

        good = '<script src="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets@7d611570804ee642d224c0c94165f713514d527f/initP52.js"></script>'
        findings_good = self._write_and_validate("good_sha.html", good)
        self.assertFalse(any("GOV-04" in f for f in findings_good))

    def test_ids_html_duplicados_y_aria_sin_destino(self):
        html = '<div id="sec">A</div><div id="sec" aria-controls="falta">B</div>'
        findings = self._write_and_validate("dup_aria.html", html)
        self.assertTrue(any("COD-03: ID HTML duplicado: sec" in f for f in findings))
        self.assertTrue(any("COD-03: referencia ARIA sin destino: #falta" in f for f in findings))

    def test_balance_html_y_autocierre_invalido(self):
        html_unclosed = "<div><p>Texto</div>"
        findings = self._write_and_validate("unclosed.html", html_unclosed)
        self.assertTrue(any("cierre </div> fuera de orden" in f for f in findings))

        html_selfclose = "<div/>"
        findings_sc = self._write_and_validate("sc.html", html_selfclose)
        self.assertTrue(any("autocierre HTML no admitido <div/>" in f for f in findings_sc))

    def test_css_delimiters_y_style_desbalanceado(self):
        self.assertIsNone(css_delimiters(".a { content: '{'; /* ( */ color: red; }"))
        self.assertIsNotNone(css_delimiters(".a { color: red;"))
        html = "<style>.a { color: red;</style><p>Hola</p>"
        findings = self._write_and_validate("css.html", html)
        self.assertTrue(any("CSS desbalanceado" in f for f in findings))

    def test_rutas_privadas_gov10_y_placeholders_permitidos(self):
        bad = r"<p>Ver C:\Users\demo-user\docs\a.html y file:///D:/proyecto/x.html</p>"
        findings = self._write_and_validate("priv.html", bad)
        self.assertTrue(any("GOV-10: posible ruta local privada" in f for f in findings))

        safe = r"<p>Ejemplo: C:\Users\&lt;usuario&gt;\proyecto o /home/usuario/repo</p>"
        self.assertEqual(self._write_and_validate("safe.html", safe), [])

    # CoS carga estas pruebas con su adaptador como vl. Los detalles internos son del motor.
    _js_engine = getattr(vl, "master", vl)

    def test_check_js_independent_scripts(self):
        codes = [
            "const x = 1;", "const x = 2;", "throw Error('centinela');",
            "\ufeffconst café = '🛶';\r\n// fin", "let a = 1\u2028let b = 2\u2029",
            "const require = 1;", "return 1;", "const = ;", "export default 1;",
            "/*", "*/", "with ({}) {}", "const a = 1;\nconst a = 2;",
        ]
        blocks = [(False, i, code) for i, code in enumerate(codes, 1)]
        findings = []
        with patch.object(subprocess, "run", wraps=subprocess.run) as invoke:
            self._js_engine.check_js_syntax(blocks, findings)
        self.assertEqual(invoke.call_count, 1)
        self.assertEqual(invoke.call_args.kwargs["timeout"], 15)
        self.assertEqual(findings, [
            f"COD-03: error de sintaxis JS (script, bloque en L{i})"
            for i in (7, 8, 9, 10, 11, 13)
        ])

    def test_check_js_mixed_html(self):
        html = "\r\n".join([
            '<script type="application/json">not JS</script>',
            '<script src="local.js"></script>',
            '<script>const x = 1;</script>', '<script>const = ;</script>',
            '<script type="module">export default 7</script>',
            '<script type="module">with ({}) {}</script>',
            '<script>  </script>', '<script>void 0</script>',
            '<script>throw 1;</script>',
        ])
        with patch.object(Path, "read_text", return_value=html):
            self.assertEqual(validate(Path("mixed.html"), check_js=True), [
                "COD-03: error de sintaxis JS (script, bloque en L4)",
                "COD-03: error de sintaxis JS (module, bloque en L6)",
                "COD-03: bloque JS vacío (L7)",
            ])

    def test_check_js_recover_batch_cli(self):
        html = "\n".join(f"<script>{code}</script>" for code in ("void 0", "const = ;", "void 0"))
        run = subprocess.run
        for failure, reason in [
            (subprocess.TimeoutExpired("node", 15), "en L1 (TimeoutExpired)"),
            (BrokenPipeError(), "en L1 (BrokenPipeError)"),
            (subprocess.CompletedProcess([], 1, b"", b"RangeError"), "terminó con código 1 en L1"),
            (subprocess.CompletedProcess([], 0, b"11", b""), "respuesta inválida de Node.js en L1"),
            (subprocess.CompletedProcess([], 0, b"0x1", b""), "respuesta inválida de Node.js en L1"),
        ]:
            calls = []

            def fail_once(*args, **kwargs):
                calls.append(kwargs["input"])
                if len(calls) == 1:
                    if isinstance(failure, Exception):
                        raise failure
                    return failure
                return run(*args, **kwargs)

            err = StringIO()
            with self.subTest(failure=failure), patch.object(Path, "read_text", return_value=html), \
                    patch.object(subprocess, "run", fail_once), redirect_stdout(StringIO()), redirect_stderr(err):
                self.assertEqual(main(["caso.html", "--check-js"]), 1)
                self.assertEqual(calls[1:], [b"void 0", b"const = ;", b"void 0"])
                first, second = err.getvalue().splitlines()
                self.assertIn("SIN ACCESO:", first)
                self.assertIn(reason, first)
                self.assertEqual(second, "caso.html: COD-03: error de sintaxis JS (script, bloque en L2)")

    def test_check_js_recover_later_errors(self):
        blocks = [(False, 1, "const ="), (False, 2, "void 0"), (False, 3, "return 1;")]
        syntax = subprocess.CompletedProcess([], 1, b"", b"SyntaxError")
        responses = [BrokenPipeError(), syntax, OSError(), syntax]
        findings = []
        with patch.object(subprocess, "run", side_effect=responses):
            self._js_engine.check_js_syntax(blocks, findings)
        self.assertEqual(findings, [
            "SIN ACCESO: Node.js en L1 (BrokenPipeError)",
            "COD-03: error de sintaxis JS (script, bloque en L1)",
            "SIN ACCESO: Node.js en L2 (OSError)",
            "COD-03: error de sintaxis JS (script, bloque en L3)",
        ])

    def test_check_js_recovery_deadline(self):
        blocks = [(False, line, "void 0") for line in range(1, 65)]
        findings = []
        with patch("time.monotonic", side_effect=[0, 1] + [16] * 63), \
                patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("node", 15)) as invoke:
            self._js_engine.check_js_syntax(blocks, findings)
        self.assertEqual([call.kwargs["timeout"] for call in invoke.call_args_list], [15, 14])
        self.assertEqual(findings, [
            f"SIN ACCESO: Node.js en L{line} (TimeoutExpired)" for line in range(1, 65)
        ])

    def test_check_js_one_shot_triples(self):
        for outer in (list, tuple, iter):
            with self.subTest(outer=outer):
                findings = []
                blocks = outer([iter((False, 1, "=")), iter((False, 2, "0"))])
                self._js_engine.check_js_syntax(blocks, findings)
                self.assertEqual(findings, ["COD-03: error de sintaxis JS (script, bloque en L1)"])

    def test_check_js_windows_payload_bytes(self):
        # Contar el JSON real, incluidos corchetes, comillas, separadores y escapes.
        for marker in ("", "🛶", '"', "\\", "\n", "\x00"):
            first = "/*" + marker + "*/"
            overhead = len(json.dumps([first, "/**/"], ensure_ascii=False).encode("utf-8"))
            for extra in (0, 1):
                second = "/*" + "x" * (2048 - overhead + extra) + "*/"
                blocks = [(False, 1, first), (False, 2, second)]
                payload = json.dumps([first, second], ensure_ascii=False).encode("utf-8")
                with self.subTest(marker=marker, extra=extra), patch.object(self._js_engine.sys, "platform", "win32"), \
                        patch.object(self._js_engine.shutil, "which", return_value="node"), \
                        patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                            [], 0, b"00" if not extra else b"", b"")) as invoke:
                    findings = []
                    self._js_engine.check_js_syntax(blocks, findings)
                    self.assertEqual(findings, [])
                    self.assertEqual([call.kwargs["input"] for call in invoke.call_args_list],
                                     [payload] if not extra else [first.encode(), second.encode()])

    def test_check_js_windows_order_and_recovery(self):
        large = "/*" + "x" * 3000 + "*/"
        sources = [large, large, "void 0", "const =", large, "=", "'\ud800'"]
        blocks = [iter((False, i, code)) for i, code in enumerate(sources, 1)]
        ok = subprocess.CompletedProcess([], 0, b"", b"")
        bad = subprocess.CompletedProcess([], 1, b"", b"SyntaxError")
        responses = [ok, ok, BrokenPipeError(), ok, bad, ok, bad]
        findings = []
        with patch.object(self._js_engine.sys, "platform", "win32"), patch.object(self._js_engine.shutil, "which", return_value="node"), \
                patch.object(subprocess, "run", side_effect=responses) as invoke, \
                self.assertRaises(UnicodeEncodeError):
            self._js_engine.check_js_syntax(blocks, findings)
        self.assertEqual([call.kwargs["input"] for call in invoke.call_args_list], [
            large.encode(), large.encode(), b'["void 0", "const ="]', b"void 0", b"const =", large.encode(), b"=",
        ])
        self.assertEqual(findings, [
            "SIN ACCESO: Node.js en L3 (BrokenPipeError)",
            "COD-03: error de sintaxis JS (script, bloque en L4)",
            "COD-03: error de sintaxis JS (script, bloque en L6)",
        ])

    def test_check_js_generators(self):
        for codes in ([], ["void 0"], ["throw 1", "const ="]):
            findings = []
            self._js_engine.check_js_syntax(((False, i, code) for i, code in enumerate(codes, 1)), findings)
            self.assertEqual(findings, [] if len(codes) < 2 else [
                "COD-03: error de sintaxis JS (script, bloque en L2)"
            ])

    def test_check_js_strict_utf8(self):
        for char in ("\ud800", "\udfff", "\ud800\udfff"):
            findings = []
            with self.subTest(char=char), self.assertRaises(UnicodeEncodeError):
                self._js_engine.check_js_syntax([(False, 1, "const ="), (False, 2, f"'{char}'")], findings)
            self.assertEqual(findings, ["COD-03: error de sintaxis JS (script, bloque en L1)"])

    def test_check_js_incomplete_batch(self):
        blocks = [(False, 3, "void 0"), (False, 8, "throw 1")]
        with patch.object(self._js_engine.shutil, "which", return_value=None):
            findings = []
            self._js_engine.check_js_syntax(blocks, findings)
            self.assertEqual(findings, ["SIN ACCESO: --check-js requiere 'node' disponible en PATH"])
        for failure, reason in [
            (OSError(), "(OSError)"),
            (subprocess.TimeoutExpired("node", 15), "(TimeoutExpired)"),
            (subprocess.CompletedProcess([], -9, b"00", b"SyntaxError"), "código -9"),
            (subprocess.CompletedProcess([], 0, b"0", b""), "respuesta"),
            (subprocess.CompletedProcess([], 0, b"00x", b""), "respuesta"),
            (subprocess.CompletedProcess([], 0, b"02", b""), "respuesta"),
        ]:
            with self.subTest(reason=reason), patch.object(subprocess, "run", side_effect=[failure] * 3):
                findings = []
                self._js_engine.check_js_syntax(blocks, findings)
                self.assertEqual(len(findings), 2)
                for msg, line in zip(findings, (3, 8)):
                    self.assertTrue(msg.startswith("SIN ACCESO:"))
                    self.assertIn(f"L{line}", msg)
                    self.assertIn(reason, msg)

    def test_check_js_internal_error_isolated(self):
        blocks = [(False, 1, "void 0"), (False, 2, "void 1"), (False, 3, "const =")]
        for rc in (0, 1):
            responses = [subprocess.CompletedProcess([], 0, b"0E1", b""),
                         subprocess.CompletedProcess([], rc, b"", b"RangeError")]
            with self.subTest(rc=rc), patch.object(subprocess, "run", side_effect=responses) as invoke:
                findings = []
                self._js_engine.check_js_syntax(blocks, findings)
                self.assertEqual(invoke.call_args.kwargs["input"], b"void 1")
                self.assertEqual(len(findings), 2)
                self.assertTrue(findings[0].startswith("SIN ACCESO:"))
                self.assertIn("L2", findings[0])
                self.assertEqual(findings[1], "COD-03: error de sintaxis JS (script, bloque en L3)")

    def test_check_js_batch_limits(self):
        small = (False, 1, "void 0")
        large = (False, 2, "/*" + "x" * 262144 + "*/")
        with patch.object(subprocess, "run", wraps=subprocess.run) as invoke:
            findings = []
            self._js_engine.check_js_syntax([small] * 65 + [large, small, small], findings)
            self.assertEqual(findings, [])
            self.assertEqual(invoke.call_count, 4)
            self.assertEqual(invoke.call_args_list[2].kwargs["input"], large[2].encode())

    def test_check_js_valido_e_invalido(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok_path = Path(tmp) / "ok.html"
            ok_path.write_text("<script>const x = 1 + 2;</script>", encoding="utf-8")
            self.assertEqual(validate(ok_path, check_js=True), [])

            bad_path = Path(tmp) / "bad.html"
            bad_path.write_text("<script>const x = (;</script>", encoding="utf-8")
            findings = validate(bad_path, check_js=True)
            self.assertTrue(any("error de sintaxis JS" in f for f in findings))

    def test_compare_pair_ok_y_desfase(self):
        es = (
            '<div id="p52-report" lang="es">'
            '<script type="application/ld+json">{"@type":"TechArticle","inLanguage":"es"}</script>'
            '<h1 id="t1">Título</h1><img src="a.png" alt="a"><svg><rect id="r1"/></svg></div>'
        )
        en_ok = (
            '<div id="p52-report" lang="en">'
            '<script type="application/ld+json">{"@type":"TechArticle","inLanguage":"en"}</script>'
            '<h1 id="t1">Title</h1><img src="a.png" alt="a"><svg><rect id="r1"/></svg></div>'
        )
        en_bad = (
            '<div id="p52-report" lang="es">'
            '<script type="application/ld+json">{"@type":"TechArticle","inLanguage":"en"}</script>'
            '<h1 id="t2">Title</h1><img src="b.png" alt="b"></div>'
        )
        with tempfile.TemporaryDirectory() as tmp:
            p_es = Path(tmp) / "es.html"
            p_en_ok = Path(tmp) / "en_ok.html"
            p_en_bad = Path(tmp) / "en_bad.html"
            p_es.write_text(es, encoding="utf-8")
            p_en_ok.write_text(en_ok, encoding="utf-8")
            p_en_bad.write_text(en_bad, encoding="utf-8")

            fa, fb, fp = compare_pair(p_es, p_en_ok)
            self.assertEqual((fa, fb, fp), ([], [], []))
            self.assertEqual(main([str(p_es), "--pair", str(p_en_ok)]), 0)

            _, _, fp_bad = compare_pair(p_es, p_en_bad)
            self.assertTrue(any("IDs solo en" in f for f in fp_bad))
            self.assertTrue(any("distinto número de SVG" in f for f in fp_bad))
            self.assertTrue(any("fuentes src" in f for f in fp_bad))
            self.assertEqual(main([str(p_es), "--pair", str(p_en_bad)]), 1)

    def test_pair_version_y_graph_y_locale(self):
        def doc(lang, ver):
            return (
                f'<div id="p52-report" lang="{lang}"><h1>Informe</h1>'
                f'<script type="application/ld+json">{{"@graph":[{{"@type":"TechArticle",'
                f'"inLanguage":"{lang[:2]}","version":"{ver}"}}]}}</script></div>'
            )

        with tempfile.TemporaryDirectory() as tmp:
            p_es = Path(tmp) / "es.html"
            p_en = Path(tmp) / "en.html"
            p_es.write_text(doc("es", "V.23.7"), encoding="utf-8")
            p_en.write_text(doc("en-GB", "V.23.6"), encoding="utf-8")
            self.assertEqual(main([str(p_es), "--pair", str(p_en)]), 1)

            p_en.write_text(doc("en-GB", "V.23.7"), encoding="utf-8")
            self.assertEqual(main([str(p_es), "--pair", str(p_en)]), 0)

    def test_idioma_incoherente_en_archivo_individual(self):
        html = '<html lang="en"><div id="p52-report" lang="es"><h1>Hola</h1></div></html>'
        findings = self._write_and_validate("lang.html", html)
        self.assertTrue(any("COD-07: idioma incoherente" in f for f in findings))

    def test_cli_inspects_each_document_once(self):
        # Distinguish REG-36 from the optional Node syntax checks.
        scripts = {name: 'const ' + name + r' = "\u20AC";' for name in ("actual", "par", "base")}
        for args, expected in (
            ([], ["actual"]),
            (["--pair", "par.html"], ["actual", "par"]),
            (["--base", "base.html"], ["actual", "base"]),
            (["--pair", "par.html", "--base", "base.html"], ["actual", "par", "base"]),
            (["--base", "base.html", "--strict-base", "--check-js"], ["actual", "base"]),
        ):
            reads = []

            def document(path, **kwargs):
                reads.append(path.stem)
                lang = "en" if path.stem == "par" else "es"
                return f'<html lang="{lang}"><script>{scripts[path.stem]}</script></html>'

            with self.subTest(args=args), patch.object(Path, "read_text", document), \
                    patch.object(subprocess, "run", wraps=subprocess.run) as invoke, \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                self.assertEqual(main(["actual.html", *args]), 0)
                batches = [json.loads(c.kwargs["input"])["blocks"] for c in invoke.call_args_list
                           if str(vl.REG36_SCRIPT) in c.args[0]]
                self.assertEqual(batches, [[[False, scripts[name]]] for name in expected])
                self.assertEqual(reads, expected)

    def test_cli_unreadable_candidate_keeps_base_errors(self):
        for pair in ([], ["--pair", "par.html"]):
            for base, expected in (("base.html", 2), ("actual.html", 1)):
                reads = []

                def document(path, **kwargs):
                    reads.append(path.name)
                    if path.name == "actual.html":
                        raise FileNotFoundError("private")
                    return '<html lang="en"><p id="a">ok</p></html>'

                out = StringIO()
                with self.subTest(pair=pair, base=base), patch.object(Path, "read_text", document), \
                        redirect_stdout(out), redirect_stderr(out):
                    self.assertEqual(main(["actual.html", *pair, "--base", base]), expected)
                    self.assertEqual(reads.count("actual.html"), 1)
                    self.assertIn("CONSERVACIÓN", out.getvalue())
                    self.assertIn("SIN ACCESO", out.getvalue())
                    self.assertEqual("--base apunta al mismo archivo" in out.getvalue(), expected == 1)
                    self.assertNotIn("sin pérdidas", out.getvalue())
                    self.assertNotIn("private", out.getvalue())

    def test_compare_base_perdidas_y_adiciones(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base.html"
            cur = Path(tmp) / "cur.html"
            base.write_text(
                '<div id="p52-report" lang="es"><h1 id="a">A</h1><style>h1{color:red}</style><script>void 0</script></div>',
                encoding="utf-8",
            )
            cur.write_text('<div id="p52-report" lang="es"><h1 id="b">B</h1></div>', encoding="utf-8")
            findings = compare_base(cur, base)
            self.assertTrue(any("IDs ausentes" in f for f in findings))
            self.assertTrue(any("JavaScript" in f for f in findings))
            self.assertTrue(any("style" in f for f in findings))
            self.assertEqual(main([str(cur), "--base", str(base)]), 1)

            cur.write_text(base.read_text(encoding="utf-8").replace("</div>", '<p id="b">B</p></div>'), encoding="utf-8")
            self.assertEqual(main([str(cur), "--base", str(base)]), 0)

    def test_module_y_no_ejecucion_js_y_salidas_sin_acceso(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "must-not-exist"
            page = Path(tmp) / "mod.html"
            page.write_text(
                '<script type="application/json">{"list":[]}</script>'
                '<script type="module">export default 7</script>'
                '<script>require("fs").writeFileSync(process.env.NAUSCOPIO_TEST_MARKER,"x")</script>',
                encoding="utf-8",
            )
            # En Windows restaurar os.environ entero puede eliminar variables vacías de Git.
            # El marcador solo se necesita en el proceso hijo de Node.
            child_env = dict(os.environ, NAUSCOPIO_TEST_MARKER=str(marker))
            with patch.object(vl.subprocess, "run", partial(subprocess.run, env=child_env)):
                self.assertEqual(main([str(page), "--check-js"]), 0)
            self.assertFalse(marker.exists())

            page.write_text('<script type="module">with ({}) {}</script>', encoding="utf-8")
            self.assertEqual(main([str(page), "--check-js"]), 1)

            page.write_text("<script>const a = 1;</script>", encoding="utf-8")
            with patch.object(vl.shutil, "which", return_value=None):
                self.assertEqual(main([str(page), "--check-js"]), 2)
            with patch.object(vl.subprocess, "run", side_effect=subprocess.TimeoutExpired("node", 15)):
                self.assertEqual(main([str(page), "--check-js"]), 2)
            self.assertEqual(main([str(page), "--base", str(Path(tmp) / "missing.html")]), 2)

    def test_rutas_privadas_omitidas_y_jsonld_estricto_y_script_src(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "priv.html"
            page.write_text(r"<!-- C:\Users\perfil-secreto\docs\a.html -->", encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf), redirect_stderr(buf):
                code = main([str(page)])
            self.assertEqual(code, 1)
            self.assertIn("GOV-10", buf.getvalue())
            self.assertNotIn("perfil-secreto", buf.getvalue())

            for bad_ld in ["  ", '{"v": NaN}', '{"v": Infinity}']:
                html = f'<script type="application/ld+json; charset=utf-8">{bad_ld}</script>'
                self.assertTrue(any("COD-07" in f for f in self._write_and_validate("ld.html", html)))

            self.assertTrue(any("src de <script> vacío" in f for f in self._write_and_validate("s.html", '<script src=""></script>')))
            self.assertTrue(
                any("GOV-04" in f for f in self._write_and_validate("j.html", '<script src="https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets/x.js"></script>'))
            )

    def test_base_vacia_y_type_no_hashable_y_par_ausente(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok = Path(tmp) / "ok.html"
            empty = Path(tmp) / "empty.html"
            bad = Path(tmp) / "bad.html"
            ok.write_text('<div id="p52-report" lang="es"><h1 id="a">A</h1></div>', encoding="utf-8")
            empty.write_text("", encoding="utf-8")
            bad.write_text('<img src="null">', encoding="utf-8")

            # Base vacía debe fallar con código 1, nunca 0
            self.assertEqual(main([str(ok), "--base", str(empty)]), 1)
            # @type no hashable en JSON-LD debe dar COD-07 (sin TypeError)
            self.assertTrue(
                any(
                    "COD-07" in f
                    for f in self._write_and_validate("obj_type.html", '<script type="application/ld+json">{"@type":[{}]}</script>')
                )
            )
            # Si falta --pair, los defectos del archivo presente se siguen reportando (salida 1)
            self.assertEqual(main([str(bad), "--pair", str(Path(tmp) / "missing.html")]), 1)

            # Con --check-js y --pair ausente, no repite el análisis JS del archivo presente
            js_ok = Path(tmp) / "js_ok.html"
            js_ok.write_text("<script>const n = 1;</script>", encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf), redirect_stderr(buf):
                code = main([str(js_ok), "--pair", str(Path(tmp) / "missing.html"), "--check-js"])
            self.assertEqual(code, 2)
            self.assertEqual(buf.getvalue().count("js_ok.html: Bloques de JS embebido: 1"), 1)

            # Error UTF-8 en --pair se atribuye al archivo --pair, no al principal
            bad_utf8 = Path(tmp) / "bad_utf8.html"
            bad_utf8.write_bytes(b"\xff\xfe<h1>bad</h1>")
            buf2 = StringIO()
            with redirect_stdout(buf2), redirect_stderr(buf2):
                code2 = main([str(ok), "--pair", str(bad_utf8)])
            self.assertEqual(code2, 1)
            self.assertIn("bad_utf8.html:", buf2.getvalue())
            self.assertNotIn("ok.html: 'utf-8'", buf2.getvalue())

    def test_p2_base_mismo_archivo_idioma_xml_entidad_js_clasico_y_utm(self):
        with tempfile.TemporaryDirectory() as tmp:
            es = Path(tmp) / "es.html"
            nolang = Path(tmp) / "nolang.html"
            bad_xml = Path(tmp) / "mal.xml"
            img = Path(tmp) / "img.html"
            cdn = Path(tmp) / "cdn.html"
            ret = Path(tmp) / "ret.html"
            utm = Path(tmp) / "utm.html"

            es.write_text('<html lang="es"><p id="x">a</p><script>void 0</script></html>', encoding="utf-8")
            nolang.write_text('<p id="x">a</p><script>void 0</script>', encoding="utf-8")
            bad_xml.write_text('<?xml version="1.0" encoding="NAUSCOPIO-X"?><x/>', encoding="utf-8")
            img.write_text("<img>", encoding="utf-8")
            cdn.write_text('<script src="https://cdn&#46;jsdelivr.net/gh/nauscopio/nauscopio-assets/demo.js"></script>', encoding="utf-8")
            ret.write_text("<script>return 1;</script>", encoding="utf-8")
            utm.write_text('<a href="https://example.invalid/?utm_source=test&amp;token=SECRETO">demo</a>', encoding="utf-8")

            self.assertEqual(main([str(es), "--base", str(es)]), 1)
            self.assertEqual(main([str(nolang), "--base", str(es)]), 1)
            buf_xml = StringIO()
            with redirect_stdout(buf_xml), redirect_stderr(buf_xml):
                self.assertEqual(main([str(bad_xml), str(img)]), 1)
            self.assertIn("sin atributo alt", buf_xml.getvalue())
            self.assertEqual(main([str(cdn)]), 1)
            self.assertEqual(main([str(ret), "--check-js"]), 1)
            buf_utm = StringIO()
            with redirect_stdout(buf_utm), redirect_stderr(buf_utm):
                self.assertEqual(main([str(utm)]), 1)
            self.assertIn("utm_source", buf_utm.getvalue())
            self.assertNotIn("SECRETO", buf_utm.getvalue())

    def test_jsdelivr_consulta_fragmento_entidades_y_jsonld_profundo(self):
        base_url = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets"
        valid = "@" + "a" * 40
        cases = [
            ("q.html", f'<script src="{base_url}?ver=1"></script>', 1),
            ("h.html", f'<script src="{base_url}#x"></script>', 1),
            ("ok.html", f'<script src="{base_url}{valid}&#47;x.js"></script>', 0),
            ("two.html", f'<script src="{base_url}&#47;x.js"></script>' * 2, 2),
            ("x.xml", f'<?xml version="1.0" encoding="UTF-8"?><root><script src="{base_url}&#47;x.js"></script></root>', 1),
        ]
        for name, content, expected_gov04 in cases:
            findings = self._write_and_validate(name, content)
            self.assertEqual(sum(1 for f in findings if "GOV-04" in f), expected_gov04, name)

        with tempfile.TemporaryDirectory() as tmp:
            deep = Path(tmp) / "deep.html"
            img = Path(tmp) / "img.html"
            deep.write_text(f'<script type="application/ld+json">{"[" * 1500}1{"]" * 1500}</script>', encoding="utf-8")
            img.write_text("<img>", encoding="utf-8")
            buf_solo = StringIO()
            with redirect_stdout(buf_solo), redirect_stderr(buf_solo):
                self.assertEqual(main([str(deep)]), 2)
            buf_batch = StringIO()
            with redirect_stdout(buf_batch), redirect_stderr(buf_batch):
                self.assertEqual(main([str(deep), str(img)]), 1)
            self.assertIn("sin atributo alt", buf_batch.getvalue())
            self.assertNotIn("RecursionError", buf_batch.getvalue())

    def test_atributos_compuestos_metadatos_ilegibles_y_xml_profundo(self):
        cdn = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets"
        url = cdn + "/a.png"
        pinned = cdn + "@" + "a" * 40 + "/a.png"
        port = url.replace(".net/", ".net:443/")
        root_xml = '<?xml version="1.0" encoding="UTF-8"?><root xmlns:expr="urn:expr">'

        cases = [
            ("css.html", f'<div style="background-image:url({url})"></div>', 1),
            ("s1.html", f'<img src="x" alt="" srcset="x.png 1x, {url} 2x">', 1),
            ("s2.html", f'<img src="x" alt="" srcset="x.png 1x,{url} 2x">', 1),
            ("s3.html", f'<img src="x" alt="" srcset="{url} 1x, {url} 2x">', 2),
            ("s4.html", f'<img src="x" alt="" srcset="{pinned} 1x, {pinned} 2x">', 0),
            ("expr.xml", root_xml + f'<script expr:src="&quot;{url}&quot;"/></root>', 1),
            ("css.xml", root_xml + f'<box style="background:url({url})"/></root>', 1),
            ("port.html", f'<script src="{port}"></script>', 1),
            ("ext.html", f'<a href="https://example.invalid/?next={url}">Texto</a>', 0),
        ]
        for name, content, exp in cases:
            findings = self._write_and_validate(name, content)
            self.assertEqual(sum(1 for f in findings if "GOV-04" in f), exp, name)

        def article(lang, depth):
            item = '{"@type":"Article","version":"1","inLanguage":"' + lang + '"}'
            graph = "[" * depth + item + "]" * depth
            return f'<p id="x"></p><script type="application/ld+json">{{"@graph":{graph}}}</script>'

        with tempfile.TemporaryDirectory() as tmp:
            es1 = Path(tmp) / "es1.html"
            en_deep = Path(tmp) / "en_deep.html"
            es_deep = Path(tmp) / "es_deep.html"
            xml_deep = Path(tmp) / "deep.xml"
            img = Path(tmp) / "img.html"

            es1.write_text(article("es", 1), encoding="utf-8")
            en_deep.write_text(article("en", 1500), encoding="utf-8")
            es_deep.write_text(article("es", 1500), encoding="utf-8")
            xml_deep.write_text(root_xml + "<x>" * 1500 + "</x>" * 1500 + "</root>", encoding="utf-8")
            img.write_text("<img>", encoding="utf-8")

            self.assertEqual(main([str(es1), "--pair", str(en_deep)]), 2)
            self.assertEqual(main([str(es1), "--base", str(es_deep)]), 2)
            self.assertEqual(main([str(es_deep), "--base", str(es1)]), 2)

            buf = StringIO()
            with redirect_stdout(buf), redirect_stderr(buf):
                code = main([str(xml_deep), str(img)])
            self.assertEqual(code, 1)
            self.assertIn("sin atributo alt", buf.getvalue())
            self.assertNotIn("RecursionError", buf.getvalue())


    def test_privacy_decoded_and_other_windows_roots(self):
        cases = [
            r'<p>D:\Workspace\demo-fixture\private.html</p>',
            r'<p>&#67;:\Users\demo-fixture\private.html</p>',
            r'<p>D:\Workspace\example\private.html</p>',
            '<svg xmlns="http://www.w3.org/2000/svg"><desc>/home/demo-fixture/private/a.html</desc></svg>',
        ]
        for i, content in enumerate(cases):
            name = f"fixture-{i}.svg" if i == 3 else f"fixture-{i}.html"
            findings = self._write_and_validate(name, content)
            self.assertTrue(any("GOV-10" in f for f in findings), name)
            self.assertNotIn("demo-fixture", str(findings))
        self.assertEqual(self._write_and_validate(
            "placeholder.html", r'<p>C:\RUTA\AL\PROYECTO\assets</p>'
        ), [])

    def test_privacy_svg_utf16_and_xml_entities(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fixture.svg"
            for encoding in ("utf-16", "utf-16-le", "utf-16-be"):
                p.write_bytes(('<svg xmlns="http://www.w3.org/2000/svg">'
                               '<desc>/home/demo-fixture/private/a.html</desc></svg>').encode(encoding))
                findings = validate(p)
                self.assertTrue(any("GOV-10" in f for f in findings), encoding)
                self.assertNotIn("demo-fixture", str(findings))
            p.write_text('<svg xmlns="http://www.w3.org/2000/svg">'
                         '<desc>&#47;home/demo-fixture/private/a.html</desc></svg>', encoding="utf-8")
            self.assertTrue(any("GOV-10" in f for f in validate(p)))

    def test_preload_and_svg_asset_urls(self):
        host = "https://cdn.jsdelivr.net/gh/nauscopio/nauscopio-assets"
        good = host + "@" + "a" * 40 + "/x.png"
        bad = host + "/y.png"
        for value, count in [(good + " 1x, " + bad + " 2x", 1),
                             (bad + " 1x, " + bad + " 2x", 2),
                             ("x.png 1x, " + bad + " 2x", 1)]:
            findings = self._write_and_validate("preload.html",
                f'<link rel="preload" as="image" imagesrcset="{value}">')
            self.assertEqual(sum("GOV-04" in f for f in findings), count)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg"><image href="{bad}"/></svg>'
        self.assertTrue(any("GOV-04" in f for f in self._write_and_validate("asset.svg", svg)))

    def test_duplicate_attributes_scalar_jsonld_svg_aria(self):
        for name, content, expected in (
            ("dup.html", '<div id="a" id="b"></div>', "atributos HTML duplicados"),
            ("scalar.html", '<script type="application/ld+json">42</script>', "raíz JSON-LD"),
            ("null.html", '<script type="application/ld+json">null</script>', "raíz JSON-LD"),
            ("aria.svg", '<svg xmlns="http://www.w3.org/2000/svg" aria-controls="missing"/>', "referencia SVG sin destino"),
        ):
            self.assertTrue(any(expected in f for f in self._write_and_validate(name, content)), name)


    def test_strict_base_detects_partial_block_loss(self):
        with tempfile.TemporaryDirectory() as td:
            before, after = Path(td)/"base.html", Path(td)/"candidate.html"
            before.write_text('<p id="a"></p><script>let a=1;</script><script>let b=2;</script>'
                              '<style>p{color:red}</style><style>a{color:blue}</style>', encoding="utf-8")
            after.write_text('<p id="a"></p><script>let a=1;</script><style>p{color:red}</style>', encoding="utf-8")
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                self.assertEqual(main([str(after), "--base", str(before)]), 0)
                self.assertEqual(main([str(after), "--base", str(before), "--strict-base"]), 1)
                self.assertEqual(main([str(after), "--strict-base"]), 2)
            findings = compare_base(after, before, strict=True)
            self.assertEqual(sum("reducción de bloques" in f for f in findings), 2)


    def test_jsonld_list_root_and_unc_privacy(self):
        for payload in ("[42]", '[{"@type":"Article"}, null]', '["text"]'):
            findings = self._write_and_validate("list.html", f'<script type="application/ld+json">{payload}</script>')
            self.assertTrue(any("raíz JSON-LD contiene elementos no objeto" in f for f in findings), payload)
        self.assertEqual(self._write_and_validate("list.html",
            '<script type="application/ld+json">[{"@type":"Article"}]</script>'), [])
        for path in (r'\\fixture-server\share\private.html',
                     r'&#92;&#92;fixture-server\share\private.html',
                     'file://fixture-server/share/private.html'):
            findings = self._write_and_validate("unc.html", f"<p>{path}</p>")
            self.assertTrue(any("GOV-10" in f for f in findings))
            self.assertNotIn("fixture-server", str(findings))

    def test_xml_declaration_decoded_before_checking(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/"test.xml"
            good = '<?xml version="1.0" encoding="UTF-16"?><root/>'
            p.write_bytes(good.encode("utf-16"))
            self.assertEqual(validate(p), [])
            p.write_bytes(("\n" + good).encode("utf-16"))
            with self.assertRaises(vl.ElementTree.ParseError):
                validate(p)
            p.write_text("<root/>", encoding="utf-8")
            self.assertTrue(any("REG-09" in f for f in validate(p)))


if __name__ == "__main__":
    unittest.main()
