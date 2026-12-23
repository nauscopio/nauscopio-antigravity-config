"""REG-36. HTML sintético ES/EN, sin ejecutar código de las páginas."""
import json
from itertools import product
import subprocess
import unittest
from unittest.mock import patch
from tools import validate_local as vl
from tools.validate_local import HtmlChecksParser, SvgChecks


def parse(text):
    checks = SvgChecks()
    parser = HtmlChecksParser(checks)
    parser.feed(text)
    parser.close()
    return parser, checks.findings


class BloggerTests(unittest.TestCase):
    def test_roundtrip(self):
        for lang, label in [('es', 'Importe'), ('en', 'Amount')]:
            js = r'const result = 2*3+" \u20AC"; const desc = "' + label + ': "+result;'
            ld = r'{"name":"Balearic Islands\u2019 data"}'
            html = (f'<html lang="{lang}"><script>{js}</script>'
                    f'<script type="application/ld+json">{ld}</script></html>')
            def blogger(s):
                return s.replace('€', '&#8364;').replace('’', '&#8217;')
            protected = blogger(html.encode().decode())
            parser, issues = parse(protected)
            self.assertFalse(issues)
            code = parser.inline_js_blocks[0][2]
            self.assertEqual(code, js)
            out = subprocess.check_output(['node', '-e', code +
                'console.log(JSON.stringify([result,desc]))'])
            self.assertEqual(json.loads(out), ['6 €', label + ': 6 €'])
            self.assertEqual(parser.json_ld_objects[0]['name'], 'Balearic Islands’ data')
            raw = html.replace(r'\u20AC', '€').replace(r'\u2019', '’')
            for variant in (raw, blogger(raw)):
                _, errors = parse(variant)
                self.assertEqual(len(errors), 2)
                self.assertTrue(all(x.startswith('REG-36:') for x in errors), errors)

    def test_scope(self):
        self.assertFalse(parse('<p>€ ’ &#8217;</p><script src="x.js"></script>')[1])

    def test_cli_warnings_and_failures(self):
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        from pathlib import Path
        from tools.validate_local import main
        for js, result, note in [
            ('/* € */ const x=1;', 0, True),
            (r'const ratio = obj.in / count; const money = "\u0026#8364;"; // EUR', 1, False),
            (r'const ratio = obj?.in / count; const money = "\u0026#8364;"; // EUR', 1, False),
            (r'const n=obj?.if(x) / 2; const m="\u0026#8364;"; // EUR', 1, False),
            ("const re = /'/g; // € d'exemple", 0, True),
            ("if (ok(x)) /'/g.test(name); // € d'exemple", 0, True),
            ("const n = f(x) / 2 / 3; const y = '€';", 1, False),
            ("const re = /'/g; const money = '€';", 1, False),
            (r"""const re = /[/'"]/g; const money = '€';""", 1, False),
            (r'const x="\u{26}#8364;";', 1, False),
            (r'const x="\u{20AC}";', 0, False),
            (r'const x="\\u{20AC}";', 1, False),
            ('const x = 1 / 2; const y = "€"; // /', 1, False),
            ('// "&#8364;"\nconst x=1;', 0, True),
            ('/* € */ const x="&#8364;";', 1, False),
            (r'const x="\u20AC";', 0, False),
            (r'const x="\u0026#8364;";', 1, False),
            (r'const x="\x26#8217;";', 1, False),
            (r'const x="\\u20AC";', 1, False),
            (r"const x='\\u2019';", 1, False),
            ('const x="https://example.org/€";', 1, False),
        ]:
            with self.subTest(js=js):
                out = StringIO()
                with patch.object(Path, 'read_text', return_value=f'<script>{js}</script>'), \
                        redirect_stdout(out), redirect_stderr(out):
                    self.assertEqual(main(['caso.html']), result)
                self.assertEqual('AVISO REG-36' in out.getvalue(), note)

    def test_contextual_of(self):
        for start in ('const of = 12; const n = of / 2;',
                      'const n = obj.of / 2;',
                      'const n = loop() / 2;',
                      'const n = obj?.of / 2;',
                      'const of = 6; for (let i=0; i < of / 2; i++) {}'):
            with self.subTest(start=start):
                js = start + r' const price = "\u0026#8364;"; // EUR'
                self.assertTrue(any(msg.startswith("REG-36:") for msg in parse("<script>" + js + "</script>")[1]))
        for js in ("async function f(){for await (const x of /'/g.exec(s)) {}} // € d'exemple",
                   "for (const x of /'/g.exec(s)) {} // € d'exemple",
                   "for (const of of /'/g.exec(s)) {} // € d'exemple",
                   "if (true) {} /'/g.test(name); // € d'exemple"):
            with self.subTest(js=js):
                parser, issues = parse("<script>" + js + "</script>")
                self.assertFalse(issues)
                self.assertTrue(parser.blogger_notes)

    def test_nested_for_of(self):
        # Only the outer for header may consume its separator. Vary the
        # default initializer, regexp delimiter content and following text.
        defaults = ("1", "() => 1", "() => {return 1}", "() => {return 1;}",
                    "() => {return (1);}", "function(){return 1;}")
        cases = []
        for default, quote, case in product(defaults, ("'", '"'), ("entity", "safe", "comment")):
            js = (f"const s = {json.dumps(quote)}; "
                  f"for (const [x = {default}] of /{quote}/g.exec(s)) {{}} ")
            if case == "comment":
                js += f"// € d{quote}exemple"
            else:
                value = r"\u0026#8364;" if case == "entity" else r"\u20AC"
                js += f"const price = {quote}{value}{quote};"
            cases.append((js, {"entity": "error", "comment": "note", "safe": "ok"}[case]))
        self.assert_script_cases(cases)

    def test_nested_for_control_cases(self):
        for head in ("for (const {x = () => {return 1;}} of ",
                     "for (const [x = () => {for (;;) {break;} return 1;}] of ",
                     "for (const [x = class {field = 1;}] of "):
            with self.subTest(head=head):
                js = head + r"""/'/g.exec(s)) {} const price = '\u0026#8364;';"""
                self.assertTrue(any(msg.startswith("REG-36:") for msg in parse("<script>" + js + "</script>")[1]))

    def test_group_scope_after_blocks(self):
        cases = []
        for inner, pattern in product(("try {} catch {}", "try {} catch (e) {}",
                                       "function noop() {}", "{}"),
                                      (r"\[", r"\]", r"\(", r"\{", "[(]", "[[]")):
            prefix = "const s = \"'\"; if (true) { " + inner + " /" + pattern + "/.test(s);\n} /'/g.test(s); "
            cases.append((prefix + r"const price = '\u0026#8364;';", "error"))
            cases.append((prefix + "// € d'exemple", "note"))
        self.assert_script_cases(cases)

    def assert_script_cases(self, cases):
        """Keep individual diagnostics traceable with one HTML document per matrix."""
        chunks, expected, actual = [], {}, {}
        line = 1
        for js, result in cases:
            chunk = f"<script>{js}\n</script>\n"
            chunks.append(chunk)
            expected[f"(L{line})"] = (js, result)
            line += chunk.count("\n")
        parser, errors = parse("".join(chunks))
        self.assertEqual(len(parser.inline_js_blocks), len(chunks))
        for messages, prefix, status in ((errors, "REG-36:", "error"),
                                         (parser.blogger_notes, "AVISO REG-36:", "note")):
            for msg in messages:
                self.assertTrue(msg.startswith(prefix), msg)
                location = msg.split()[-1]
                self.assertIn(location, expected)
                self.assertNotIn(location, actual)
                actual[location] = status
        for location, (js, result) in expected.items():
            with self.subTest(js=js, location=location):
                self.assertEqual(actual.get(location, "ok"), result)

    def test_group_scope_in_iife(self):
        prefix = """(() => {
  const s = "')";
  if (s) { function f() {} /[)]/.test(s); }
  /'/g.test(s);
  """
        self.assert_script_cases([
            (prefix + tail + "\n})();", expected) for tail, expected in (
                (r"const price = '\u0026#8364;';", "error"),
                ("// € d'exemple", "note"),
                (r"const price = '\u20AC';", "ok"),
                ("const price = '€';", "error"),
            )
        ])

    def test_regexp_after_declarations_and_blocks(self):
        headers = ("try {} catch {}", "try {} catch (e) {}", "function noop() {}",
                   "function* gen() {}", "class C {}", "{}", "if (true) { }",
                   "const f=1;", "for (let i of []) {}", "while(false){}")
        patterns = (r"\[", r"\]", r"\(", r"\)", r"\{", r"\}", r"\b", r"\d+",
                    r"[\(\)]", r"\.", "[[a]", "[}]", "[{]", "[(]", "[)]",
                    "[a-z]", ".*", "[a/b]", "a|b")
        endings = ((r"const price = '\u0026#8364;';", "error"),
                   (r"const price = '\u20ac';", "ok"), ("// € d'exemple", "note"))
        self.assert_script_cases(
            ("const s = \"'\"; if (true) { " + head + " /" + pattern + "/.test(s);\n"
             "} /'/g.test(s); " + tail, expected)
            for head, pattern, (tail, expected) in product(headers, patterns, endings)
        )

    def test_literal_contexts_and_templates(self):
        self.assert_script_cases([
            (r'const x = "\x26#x020AC;";', "error"),
            (r'const x = "\u{26}#0008217;";', "error"),
            (r'const x = "\u005cu2019";', "error"),
            (r'const x = "\u{0020AC}\u2019";', "ok"),
            (r'const re = /[€’]/;', "note"),
            (r'const re = /\u2019/u;', "note"),
            (r'const re = /[€]/; const price = "&#8364;";', "error"),
            ("const x = 1; // €\u2028const y = '’';", "error"),
            (r'const a = `\u20AC ${amount}`;', "ok"),
            (r'const a = `${amount} \u0026#8364;`;', "error"),
            (r'const a = `${amount ? "€" : "\u2019"}`;', "error"),
            (r'const a = `${1 + 1} ’`;', "error"),
            (r'const a = String.raw`\u20AC`;', "note"),
            (r'const a = tag`€`;', "note"),
            (r'const a = tag`\xZZ${"&#8217;"}`;', "error"),
            (r'const a = tag`ok${1 + 2}`;', "ok"),
            ("/* € */ const x = '’';", "error"),
        ])

    def test_modules_batch_scope_and_no_execution(self):
        html = (r'<script type="module">import "./unavailable"; export default "\u20ac";</script>' "\n"
                r'<script>throw new Error("never"); const x = "\u20AC";</script>' "\n"
                r'<script type="module">await 0; export default "&#8364;";</script>' "\n"
                r'<script src="omitted.js">"€"</script><script type="text/plain">"€"</script>' "\n"
                r'<script>/* ’ */ const n = 2;</script>')
        with patch.object(subprocess, "run", wraps=subprocess.run) as invoke:
            parser, errors = parse(html)
            parser.close()
            invoke.assert_called_once()
            command = invoke.call_args.args[0]
            self.assertNotIn("never", str(command))
            self.assertEqual(len(json.loads(invoke.call_args.kwargs["input"])["blocks"]), 4)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("REG-36:") and errors[0].endswith("(L3)"), errors)
        self.assertEqual(len(parser.blogger_notes), 1)
        self.assertTrue(parser.blogger_notes[0].endswith("(L5)"))

    def test_syntax_failure_is_local_to_block(self):
        html = (r'<script>export default "\u2019";</script>' "\n"
                r'<script type="module">export default "\u2019";</script>' "\n"
                r'<script>const text = "&#8217;";</script>')
        _, errors = parse(html)
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("SIN ACCESO:") and errors[0].endswith("(L1)"), errors)
        self.assertTrue(errors[1].startswith("REG-36:") and errors[1].endswith("(L3)"), errors)

    def test_acorn_distribution(self):
        import hashlib
        license_file = vl.ACORN_JS.with_name("LICENSE")
        self.assertEqual(hashlib.sha256(vl.ACORN_JS.read_bytes()).hexdigest(), vl.ACORN_SHA256)
        self.assertEqual(hashlib.sha256(license_file.read_bytes()).hexdigest(),
                         "76a876cf886ff9be2a8b5e2e86514fed06223c8c9f0c1e9ee9606e93841e00b7")

    def test_single_block_and_missing_analyzer(self):
        errors, notes = [], []
        js = r'export default "\u0026#8364;";'
        vl.check_blogger_js(js, 17, errors, notes, is_module=True)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("REG-36:") and errors[0].endswith("(L17)"))
        errors.clear()
        with patch.object(vl, "REG36_SCRIPT", vl.REG36_SCRIPT.with_name("absent.mjs")):
            vl.check_blogger_js(js, 17, errors, notes, is_module=True)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("SIN ACCESO:"))
        self.assertNotIn("absent.mjs", errors[0])
        self.assertFalse(notes)

    def test_missing_node_and_integrity_check(self):
        js = r'<script>const text = "\u20AC";</script>'
        with patch.object(vl.shutil, "which", return_value=None):
            self.assertTrue(parse(js)[1][0].startswith("SIN ACCESO:"))
            self.assertFalse(parse('<script>const x = 1;</script>')[1])
            self.assertFalse(parse(r'<script type="application/ld+json">{"a":"\u2019"}</script>')[1])
        with patch.object(subprocess, "run") as invoke:
            with patch.object(vl, "ACORN_SHA256", "0" * 64):
                self.assertTrue(parse(js)[1][0].startswith("SIN ACCESO:"))
            with patch.object(vl, "ACORN_JS", vl.ACORN_JS.with_name("absent.mjs")):
                self.assertTrue(parse(js)[1][0].startswith("SIN ACCESO:"))
            invoke.assert_not_called()

    def test_incomplete_worker_fails_closed(self):
        html = r'<script>const x = "\u20AC";</script>'
        failures = [OSError("private"), subprocess.TimeoutExpired("private", 15),
                    subprocess.CalledProcessError(1, ["private"], stderr=b"private")]
        for data in (b"private", b'["private"]', b"[]", b'["ok","ok"]', b'{"ok":1}', b'[{}]', b'\xff'):
            failures.append(subprocess.CompletedProcess([], 0, stdout=data))
        for failure in failures:
            with self.subTest(failure=failure), patch.object(subprocess, "run", side_effect=[failure]):
                parser, errors = parse(html)
                self.assertEqual(len(errors), 1)
                self.assertTrue(errors[0].startswith("SIN ACCESO:"))
                self.assertNotIn("private", errors[0])
                self.assertFalse(parser.blogger_notes)

    def test_cli_incomplete_status(self):
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        from pathlib import Path
        out = StringIO()
        with patch.object(Path, "read_text", return_value='<script>const a = "€";</script>'), \
                patch.object(vl.shutil, "which", return_value=None), \
                redirect_stdout(out), redirect_stderr(out):
            self.assertEqual(vl.main(["caso.html"]), 2)
        self.assertIn("SIN ACCESO", out.getvalue())
        self.assertNotIn("correctas", out.getvalue())

        broken = r'<script>const text = "\u20AC" + ;</script>'
        for suffix, code in (("", 2), ('<script>const x = "’";</script>', 1)):
            out = StringIO()
            with patch.object(Path, "read_text", return_value=broken + suffix), \
                    redirect_stdout(out), redirect_stderr(out):
                self.assertEqual(vl.main(["caso.html"]), code)
            self.assertIn("SIN ACCESO", out.getvalue())
            self.assertEqual("caso.html: REG-36:" in out.getvalue(), bool(suffix))

    def test_interpreted_json(self):
        for value, bad in [(r'\u2019', False), (r'\\u2019', True),
                           (r'\u0026#8364;', True), ('&#x20AC;', True)]:
            html = '<script type="application/ld+json">{"name":"' + value + '"}</script>'
            self.assertEqual(any(x.startswith('REG-36:') for x in parse(html)[1]), bad)
