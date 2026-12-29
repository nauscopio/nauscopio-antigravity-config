"""Regression tests for the design-document checker, using temporary copies."""

from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import check_design_tokens as design


ROOT = Path(__file__).resolve().parents[1]


class ReferenceTests(unittest.TestCase):
    def test_validation_reuses_completed_references_per_pass(self):
        document = '---\nbase:\n  value: 1\npair:\n  a: "{base}"\n  b: "{base}"\n---\n'
        tree = design.parse_frontmatter(document)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / design.DESIGN).write_text(document, encoding="utf-8")
            (root / "README.md").write_text("", encoding="utf-8")
            with patch.object(design, "lookup", wraps=design.lookup) as lookup:
                errors, _ = design.check(root)
                self.assertIn("Source inventory mismatch", errors[0])
                self.assertEqual(lookup.call_count, 1)
                # The second pass reaches the missing spacing token after resolution.
                with self.assertRaisesRegex(ValueError, "Missing token: spacing.gap"):
                    design.check_tokens(document, tree, "")
                self.assertEqual([c.args[1] for c in lookup.call_args_list].count("base"), 2)

    def test_expanded_mappings_are_independent(self):
        tree = {"base": {"nested": {"value": 1}}, "a": "{base}", "b": "{base}"}
        result = design.resolve(tree, tree)
        result["a"]["nested"]["value"] = 2
        self.assertEqual(result["b"]["nested"]["value"], 1)
        self.assertEqual(result["base"]["nested"]["value"], 1)
        self.assertEqual(tree["base"]["nested"]["value"], 1)
        tree["base"]["nested"]["value"] = 3
        self.assertEqual(design.resolve(tree, "{a}")["nested"]["value"], 3)
        with self.assertRaisesRegex(ValueError, "^Circular token reference: base$"):
            design.resolve(tree, "{a}", ("base",))

    def test_public_chain_keeps_one_frame_per_reference(self):
        # Compare from the same caller, without assuming its current stack depth.
        limit = sys.getrecursionlimit()
        tree = {"x0": 1}
        tree.update({f"x{i}": f"{{x{i - 1}}}" for i in range(1, limit + 1)})

        def descend(n):
            if n:
                return descend(n - 1)
            return design.lookup(tree, "x0")

        low, high = 0, limit
        while high - low > 1:
            mid = (low + high) // 2
            try:
                descend(mid)
            except RecursionError:
                high = mid
            else:
                low = mid
        self.assertEqual(design.resolve(tree, f"{{x{low}}}"), 1)

    def test_validation_does_not_skip_deep_paths(self):
        # A previously completed short path must not shorten a later chain.
        limit = sys.getrecursionlimit()
        chain = {"x0": 1}
        chain.update({f"x{i}": f"{{x{i - 1}}}" for i in range(1, limit + 1)})
        short, long = f"{{x{limit // 2}}}", f"{{x{limit}}}"
        for a, b in ((short, long), (long, short)):
            ordered = {"first": a, "second": b, **chain}
            with self.assertRaises(RecursionError):
                design.check_tokens("", ordered, "")

    def test_reference_errors_in_both_orders(self):
        pair = {"first": "{base}", "second": "{base}"}
        tree = {"base": {"x": 1}, "pair": pair, "c": "{d}", "d": "{c}", "e": "{absent}"}
        for ordered, expected in (
            (tree, "Circular token reference: d"),
            (dict(reversed(tree.items())), "Missing token: absent"),
        ):
            with self.assertRaises(ValueError) as error:
                design.check_tokens("", ordered, "")
            self.assertEqual(str(error.exception), expected)
        tree["base"]["x"] = "{changed}"
        with self.assertRaisesRegex(ValueError, "^Missing token: changed$"):
            design.check_tokens("", tree, "")


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "master"
        self.mirror = Path(self.temp.name) / "mirror"
        self.document = (ROOT / design.DESIGN).read_text(encoding="utf-8-sig")
        self.sources = {Path(p).name: p for p, _ in design.TOKEN_ROW.findall(self.document)}
        self.files = ["README.md", *design.MIRROR_FILES, *self.sources.values()]
        for rel in self.files:
            target = self.root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, target)

    def change_document(self, old, new):
        path = self.root / design.DESIGN
        data = path.read_text(encoding="utf-8-sig")
        self.assertIn(old, data)
        path.write_text(data.replace(old, new, 1), encoding="utf-8")

    def change_core(self, old, new, repin=False):
        path = self.root / self.sources["report-core.min.css"]
        data = path.read_bytes()
        self.assertIn(old, data)
        changed = data.replace(old, new, 1)
        path.write_bytes(changed)
        if repin:
            self.change_document(design.sha256(data), design.sha256(changed))

    def make_mirror(self):
        for rel in design.MIRROR_FILES:
            target = self.mirror / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.root / rel, target)

    def assert_discrepancy(self, text):
        errors, incomplete = design.check(self.root)
        self.assertTrue(any(text in error for error in errors), (errors, incomplete))
        self.assertFalse(incomplete, incomplete)

    def test_real_sources_match_and_no_writes(self):
        before = {rel: (self.root / rel).read_bytes() for rel in self.files}
        self.assertEqual(design.check(self.root), ([], []))
        self.assertEqual(before, {rel: (self.root / rel).read_bytes() for rel in self.files})

    def test_wrong_dark_value(self):
        self.change_document('bg: "#0f1115"', 'bg: "#000000"')
        self.assert_discrepancy("colors.dark.bg")

    def test_missing_dark_token(self):
        self.change_document('    muted-strong: "rgba(255,255,255,.78)"\n', "")
        self.assert_discrepancy("colors.dark.muted-strong")

    def test_extra_token(self):
        self.change_document('    bg: "#0f1115"', '    bg: "#0f1115"\n    imaginary: "#000"')
        self.assert_discrepancy("colors.dark.imaginary")

    def test_wrong_print_value(self):
        self.change_document('    orange: "#8a4800"', '    orange: "#ff8c00"')
        self.assert_discrepancy("colors.print.orange")

    def test_wrong_light_component(self):
        self.change_document('    link: "#0f5285"', '    link: "#3498db"')
        self.assert_discrepancy("colors.light-text.link")

    def test_wrong_valid_component_alias(self):
        self.change_document('textColor: "{colors.light-text.orange}"', 'textColor: "{colors.dark.red}"')
        self.assert_discrepancy("components.badge-light.textColor")

    def test_font_word_boundary(self):
        self.change_document('Segoe UI', 'SegoeUI')
        self.assert_discrepancy("typography.body.fontFamily")

    def test_source_hash_drift(self):
        self.change_core(b"--p52-bg: #0f1115", b"--p52-bg: #000000")
        errors, incomplete = design.check(self.root)
        self.assertTrue(any("SHA-256 mismatch" in e for e in errors), errors)
        self.assertTrue(any("colors.dark.bg" in e for e in errors), errors)
        self.assertFalse(incomplete)

    def test_repin_does_not_hide_token_drift(self):
        self.change_core(b"--p52-bg: #0f1115", b"--p52-bg: #000000", repin=True)
        self.assert_discrepancy("colors.dark.bg")

    def test_duplicate_root_block(self):
        self.change_core(b"#p52-report { --p52-bg:", b"#p52-report { --p52-bg: #000; } #p52-report { --p52-bg:", repin=True)
        self.assert_discrepancy("exactly one root token block")

    def test_changed_inventory(self):
        rel = self.sources["report-core.min.css"]
        p = self.root / "README.md"
        text = p.read_text(encoding="utf-8-sig")
        self.assertIn(rel.removeprefix("assets/"), text)
        p.write_text(text.replace(rel.removeprefix("assets/"), "v99.99/report-core.min.css"), encoding="utf-8")
        self.assert_discrepancy("DESIGN path differs from README inventory")

    def test_missing_source_is_incomplete(self):
        (self.root / self.sources["initP52.js"]).unlink()
        errors, incomplete = design.check(self.root)
        self.assertEqual(errors, [])
        self.assertTrue(any("initP52.js" in line for line in incomplete), incomplete)

    def test_duplicate_yaml_key_rejected(self):
        self.change_document('    bg: "#0f1115"', '    bg: "#0f1115"\n    bg: "#fff"')
        errors, incomplete = design.check(self.root)
        self.assertFalse(incomplete, incomplete)
        self.assertTrue(any("Duplicate YAML key" in x for x in errors), errors)

    def test_missing_reference_rejected(self):
        self.change_document("{colors.dark.orange}", "{colors.dark.no-such-token}")
        errors, incomplete = design.check(self.root)
        self.assertFalse(incomplete, incomplete)
        self.assertTrue(any("Missing token" in x for x in errors), errors)

    def test_circular_reference_rejected(self):
        self.change_document('    orange: "#ff8c00"', '    orange: "{colors.primary}"')
        errors, incomplete = design.check(self.root)
        self.assertFalse(incomplete, incomplete)
        self.assertTrue(any("Circular token reference" in x for x in errors), errors)

    def test_identical_mirror(self):
        self.make_mirror()
        self.assertEqual(design.check(self.root, self.mirror), ([], []))

    def test_different_mirror(self):
        self.make_mirror()
        path = self.mirror / design.SKILL
        path.write_bytes(path.read_bytes() + b"\n")
        errors, incomplete = design.check(self.root, self.mirror)
        self.assertEqual(errors, [f"Mirror differs: {design.SKILL}"])
        self.assertFalse(incomplete)

    def test_missing_mirror_file(self):
        self.make_mirror()
        (self.mirror / design.VISUAL_TESTS).unlink()
        errors, incomplete = design.check(self.root, self.mirror)
        self.assertEqual(errors, [])
        self.assertTrue(any("Mirror" in x for x in incomplete))

    def test_same_root_not_a_mirror(self):
        errors, incomplete = design.check(self.root, self.root)
        self.assertIn("Mirror must be a different root", errors)
        self.assertFalse(incomplete)

    def test_exit_codes(self):
        args = ["--master", str(self.root)]
        with redirect_stdout(StringIO()):
            self.assertEqual(design.main(args), 0)
            path = self.root / self.sources["initP52.js"]
            data = path.read_bytes()
            path.unlink()
            self.assertEqual(design.main(args), 2)
            path.write_bytes(data)
            self.change_document('bg: "#0f1115"', 'bg: "#000000"')
            self.assertEqual(design.main(args), 1)

    def test_css_custom_property_case_sensitivity(self):
        self.assertNotEqual(design.normalized("var(--P52-card)"), design.normalized("var(--p52-card)"))
        self.assertEqual(design.normalized("RGBA(255, 255, 255, .72)"), design.normalized("rgba(255,255,255,.72)"))

    def test_component_alias_rejects_same_value_other_token_or_literal(self):
        # colors.print.card and colors.light.card both resolve to "#fff", but alias must target colors.light.card
        self.change_document('backgroundColor: "{colors.light.card}"', 'backgroundColor: "{colors.print.card}"')
        self.assert_discrepancy("components.header-light.backgroundColor")
        # Direct literal "#fff" must also be rejected even though it resolves to the same value
        self.change_document('backgroundColor: "{colors.print.card}"', 'backgroundColor: "#fff"')
        self.assert_discrepancy("components.header-light.backgroundColor")


class NormalizedTests(unittest.TestCase):
    def test_literal_suffix_before_case_and_whitespace_normalization(self):
        for value, expected in (
            ("", ""), ("!", "!"), (42, "42"), ("!important\r\n", ""),
            ("\u2003A\tB , var(--Mixed)\xa0!important\n", "a b,var(--Mixed)"),
            ("A!important!important", "a!important"),
            ("A !important !important", "a !important"),
            ("A!important B", "a!important b"),
            ("A !IMPORTANT", "a !important"), ("A ! important", "a ! important"),
            ("A!!important", "a!"), (r"A\!important", "a\\"),
            ("A!important/**/", "a!important/**/"),
            ("A!important\u200b", "a!important\u200b"),
        ):
            with self.subTest(value=value):
                self.assertEqual(design.normalized(value), expected)

    def test_no_repeated_suffix_search_on_internal_spaces(self):
        from unittest.mock import patch

        # Guard against the quadratic search without relying on elapsed time.
        value = "Arial," + " " * 16384 + "sans-serif"
        with patch.object(design.re, "sub", wraps=design.re.sub) as sub:
            self.assertEqual(design.normalized(value), "arial,sans-serif")
        self.assertNotIn(r"\s*!important\s*$", [call.args[0] for call in sub.call_args_list])


if __name__ == "__main__":
    unittest.main()
