"""Synthetic configuration parity fixtures."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import shutil
import subprocess
from tools import check_config_sync as sync

class ConfigSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.master = self.root / "master"
        self.mirror = self.root / "mirror"
        for root in (self.master, self.mirror):
            for rel in sync.MIRRORS:
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                body = "---\ntrigger: always_on\n---\n# Gobernanza e Invariantes" if rel == sync.RULES[0] else "# " + rel
                p.write_text(body + "\n", encoding="utf-8")
            bodies = [sync.module_body(sync.read_text(root / name)) for name in sync.RULES]
            portable = sync.HEADER + "\n\n---\n\n".join(bodies) + "\n"
            (root / (sync.R3 if root == self.master else sync.R5)).write_text(portable, encoding="utf-8")

    def test_integrity(self):
        root = self.master
        entry = root / "AGENTS.md"
        text = (f"# Nauscopio ({sync.EDITION})\n- GOV/COD/CNT {sync.VERSION}: {', '.join(sync.MODULES[:3])}.\n"
                f"- TRA {sync.TRA}: {sync.MODULES[3]}. OPS {sync.OPS}: {sync.MODULES[4]}.\n")
        entry.write_text(text, encoding="utf-8")
        for path, version in zip(sync.RULES, [sync.VERSION] * 3 + [sync.TRA, sync.OPS]):
            title = "# Traducción\n\n**Versión:** TRA " if version == sync.TRA else "# Norma "
            if path == sync.RULES[0]:
                title = "---\ntrigger: always_on\n---\n" + title
            (root / path).write_text(title + version + "\n", encoding="utf-8")
        for name in sync.REQUIRED:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        tracked = "".join(f"H {name}\0" for name in sync.REQUIRED).encode()
        with patch.object(sync.subprocess, "check_output", return_value=tracked) as git:
            self.assertEqual(sync.check_integrity(root, entry), ([], []))
            example = f"~~~md\n- TRA {sync.TRA}: ejemplo\n~~~\n"
            entry.write_text(text + example, encoding="utf-8")
            with self.subTest(case="ejemplo"):
                self.assertEqual(sync.check_integrity(root, entry), ([], []))
            tra, ops = sync.MODULES[3:]
            for case, bad in [("solo ejemplo", text.splitlines()[0] + "\n~~~\n" + text + "~~~"),
                              ("comentario", text.replace("- GOV", "<!--\n- GOV") + "-->\n"),
                              ("comentario abierto", text.replace("- GOV", "<!--\n- GOV")),
                              ("historial", text.replace(tra, "erroneo.md") + "Historial: " + tra),
                              ("ruta incorrecta", text.replace(tra, "archivo/" + tra)),
                              ("intercambio", text.replace(tra, "XXX").replace(ops, tra).replace("XXX", ops)),
                              ("orden", text.replace(sync.MODULES[0], "XXX").replace(sync.MODULES[1], sync.MODULES[0]).replace("XXX", sync.MODULES[1])),
                              ("módulo erróneo", text.replace(sync.MODULES[1], "ausente.md")),
                              ("copia de seguridad", text.replace(".md", ".md.bak")),
                              ("copia antigua", text.replace(".md", ".md-old"))]:
                with self.subTest(case=case):
                    entry.write_text(bad, encoding="utf-8")
                    self.assertTrue(sync.check_integrity(root, entry)[0])
            for value in (sync.EDITION, sync.VERSION, sync.TRA, sync.OPS):
                with self.subTest(value=value):
                    entry.write_text(text.replace(value, value + "0"), encoding="utf-8")
                    self.assertEqual(len(sync.check_integrity(root, entry)[0]), 1)
            entry.write_text(text, encoding="utf-8")
            gov = root / sync.RULES[0]
            source = sync.read_text(gov)
            for trigger in ("model_decision", "always_on\ntrigger: model_decision",
                            'always_on\n"trigger": model_decision', "always_on_old"):
                with self.subTest(trigger=trigger):
                    gov.write_text(source.replace("always_on", trigger), encoding="utf-8")
                    self.assertTrue(sync.check_integrity(root, entry)[0])
            gov.write_text(source, encoding="utf-8")
            (root / "tools/nuevo.py").touch()
            git.return_value = tracked.replace(b"H tools/reg36.mjs", b"? tools/reg36.mjs") + (
                b"? tools/nuevo.py\0? tools/nota.md\0H tools/ausente.js\0")
            self.assertCountEqual(sync.check_integrity(root, entry)[0], [
                "Sin seguimiento en Git: tools/reg36.mjs", "Sin seguimiento en Git: tools/nuevo.py",
                "Falta en disco: tools/ausente.js"])
            git.side_effect = OSError()
            self.assertEqual(sync.check_integrity(root, entry), ([], ["Índice de Git no disponible"]))
            (root / sync.RULES[3]).write_text("# TRA\n\nTRA V0.1", encoding="utf-8")
            self.assertIn(sync.RULES[3], sync.check_integrity(root, entry)[0][0])

    def test_entry_only_without_git(self):
        root = Path(sync.__file__).resolve().parents[1]
        # A full project has AGENTS.md, the workshop has entrada-propuesta.md.
        source = root / ("entrada-propuesta.md" if (root / "entrada-propuesta.md").is_file() else "AGENTS.md")
        entry = self.root / "AGENTS.md"
        args = ["--master", str(root), "--entry-only", str(entry)]
        with patch.object(sync.subprocess, "check_output", side_effect=AssertionError), patch("builtins.print"):
            self.assertEqual(sync.main(args), 2)
            entry.write_text("# mal", encoding="utf-8")
            self.assertEqual(sync.main(args), 1)
            shutil.copyfile(source, entry)
            self.assertEqual(sync.main(args), 0)

    @unittest.skipUnless(shutil.which("git"), "Git required")
    def test_index_detects_unstaged_validator(self):
        root = self.master
        def git(*args):
            subprocess.run(["git", *args], cwd=root, capture_output=True, check=True)
        git("init", "-q")
        for name in sync.REQUIRED | {"AGENTS.md", "tools/check_config_sync.py", "tools/test_check_config_sync.py",
                                    ".agents/hooks/stop-check.mjs", "tools/test_stop_check.py"}:
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.touch()
        git("add", "--", ".")
        entry = root / "AGENTS.md"
        self.assertEqual(sync.check_index(root, entry), ([], []))
        with patch.object(Path, "is_symlink", lambda p: p == entry), \
                patch.object(Path, "resolve", lambda p: root / "tools/validate_local.py" if p == entry else p):
            errors, _ = sync.check_index(root, entry)
            self.assertTrue(any("enlace simbólico" in error for error in errors))
        (root / "tools/validate_local.py").write_text("# REG-36\n", encoding="utf-8")
        index = root / ".git/index"
        before = index.read_bytes()
        errors, missing = sync.check_index(root, entry)
        self.assertFalse(missing)
        self.assertTrue(any("tools/validate_local.py" in err for err in errors))
        self.assertEqual(before, index.read_bytes())
        git("add", "--", "tools/validate_local.py")
        self.assertEqual(sync.check_index(root, entry), ([], []))

    @unittest.skipUnless(shutil.which("git"), "Git required")
    def test_public_config_index(self):
        names = ("global/skills/demo/SKILL.md", "profiles/a/.agents/skills/demo/references/a.md",
                 "profiles/orca/AGENTS.md", "profiles/a/AGENTS.override.md",
                 "global/mcp_config.example.json", "examples/nauscopio/tools/mcp-assets-readonly.example.json")
        root = self.root / "public"
        root.mkdir()
        for name in (*names, "notes.md"):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"original\n")
        def git(*args):
            subprocess.run(["git", *args], cwd=root, capture_output=True, check=True)
        git("init", "-q")
        git("add", "--", ".")
        def check():
            return sync.public_config_index(root, sync.public_files(root))
        index = root / ".git/index"
        before = index.read_bytes()
        (root / "notes.md").write_bytes(b"outside selection\n")
        self.assertEqual(check(), ([], []))
        for name in names:
            with self.subTest(name=name):
                (root / name).write_bytes(b"modified\n")
                self.assertEqual(check(), (["Índice distinto del archivo probado: " + name], []))
                (root / name).write_bytes(b"original\n")
                self.assertEqual(check(), ([], []))
        extra = "global/skills/demo/new.md"
        (root / extra).touch()
        self.assertEqual(check(), (["Ausente del índice: " + extra], []))
        self.assertEqual(before, index.read_bytes())

    def test_public_instructions(self):
        for head in ("", "---\nname: ejemplo\ndescription: Uso\n---\n"):
            def check(body):
                return sync.has_instructions(head + body, skill=bool(head))
            self.assertFalse(sync.has_instructions(head.rstrip(), skill=bool(head)))
            for empty in ("", "  \n", "# Título\n<!-- nota\ninterna -->\n", "---\n---\n# Título", "---\n\n---"):
                self.assertFalse(check(empty))
            for body in ("# Uso\nConsulta [la guía](guia.md).", "#etiqueta útil",
                         "---\n\nComprueba la fuente.\n\n---", "---\nComprueba la fuente.\n---"):
                self.assertTrue(check(body))

    def test_public_instruction_blocks(self):
        for skill, eol, prefix in product((False, True), ("\n", "\r\n", "\r"),
                                          ("", "- ", "> ", "1. > ", "> + ")):
            head = ["---", "name: demo", "---"] if skill else []
            def check(*lines):
                return sync.has_instructions(eol.join(head + list(lines)), skill=skill)

            with self.subTest(skill=skill, eol=eol, prefix=prefix):
                self.assertFalse(check(prefix + "## Demo"))
                self.assertFalse(check("~~~", prefix + "# Demo", "> ~~~", "Example", "~~~"))
                self.assertTrue(check("> - ~~~", ">   code", ">   ~~~", "> Check."))
                self.assertFalse(check(prefix + "<!-- Example -->"))
                self.assertTrue(check(prefix + "Check the source."))
                self.assertTrue(check(prefix + "<!--", "~~~", "-->", "Check."))
                for marker in ("~~~~", "````"):
                    opening = prefix + marker + " txt"
                    self.assertFalse(check(opening, "Example", marker))
                    self.assertTrue(check(opening, "<!--", marker + "\t ", "Check."))
                    for wrong in (marker[:-1], marker + " text", "~~~" if marker[0] == "`" else "```"):
                        self.assertFalse(check(opening, wrong, "Example", marker))
                for sep in "\v\f\x1c\x1d\x1e\x85\u2028\u2029":
                    self.assertFalse(check(prefix + "# Demo" + sep + "Example"))
                    self.assertFalse(check(prefix + "~~~", "~~~" + sep, "Example", "~~~"))

    def test_literal_markers_inside_public_fences(self):
        # A list continues with indentation, a quote with its own > markers.
        containers = (("- ", "  "), ("> ", "> "), ("> - ", ">   "),
                      ("1. > ", "   > "), ("- > > ", "  > > "), ("-\t", "\t"))
        for skill, eol, (opening, continuation), marker in product(
                (False, True), ("\n", "\r\n", "\r"), containers, ("~~~", "```")):
            head = ["---", "name: demo", "description: Check", "---"] if skill else []
            for literal in ("> ", "- ", "1. ", "+\t"):
                with self.subTest(skill=skill, eol=eol, opening=opening, marker=marker, literal=literal):
                    start = head + [opening + marker, continuation + literal + marker]
                    end = continuation + marker
                    self.assertTrue(sync.has_instructions(eol.join(start + [end, "Lee."]), skill=skill))
                    example = start + [continuation + "example", end + "\t "]
                    self.assertFalse(sync.has_instructions(eol.join(example), skill=skill))

    def test_skill_frontmatter_delimiters(self):
        markers = ("---", "  ---", "---  ", "\t---", "---\t", " \t---\t ")
        for opening, closing, eol in product(markers, markers, ("\n", "\r\n")):
            head = eol.join((opening, "name: demo", "description: Test", closing))
            with self.subTest(opening=opening, closing=closing, eol=eol):
                for body in ("", eol, eol + "# Demo"):
                    self.assertFalse(sync.has_instructions(head + body, skill=True))
                self.assertTrue(sync.has_instructions(head + eol + "Check the source.", skill=True))

    def test_only_initial_skill_block_is_metadata(self):
        block = "---  \nCheck the source.\n\t---\n# Demo"
        self.assertTrue(sync.has_instructions("\n" + block, skill=True))
        self.assertTrue(sync.has_instructions(block, skill=False))
        self.assertTrue(sync.has_instructions("\n" + block, skill=False))

    def test_public_mcp_examples(self):
        import json
        assets = "examples/nauscopio/tools/mcp-assets-readonly.example.json"
        for text in ("{", "null", "{}", '{"mcpServers":{}}', '{"mcpServers":{"x":{}}}'):
            self.assertTrue(sync.check_mcp_example(assets, text))
        def example(args):
            return json.dumps({"mcpServers": {"demo": {"command": "npx", "args": args}}})
        valid = '{"mcpServers":{"x":{"command":"demo","timeout":%s}}}'
        for token in ("NaN", "Infinity", "-Infinity"):
            self.assertTrue(sync.check_mcp_example(assets, valid % token))
            self.assertFalse(sync.check_mcp_example(assets, valid % json.dumps(token)))
        flags = ["--read-only", "--confine-roots"]
        for package in ("@modelcontextprotocol/server-filesystem", "@modelcontextprotocol/server-filesystem@0"):
            self.assertFalse(sync.check_mcp_example(assets, example([package, *reversed(flags)])))
            self.assertFalse(sync.check_mcp_example(assets, example([package, *flags, "--", "assets"])))
            for prefix in (["--"], ["--read-only-dir"], ["--transport"]):
                self.assertTrue(sync.check_mcp_example(assets, example([package, *prefix, *flags])))
            self.assertTrue(sync.check_mcp_example(assets, example([package, flags[0], "--", flags[1]])))
            for flag in flags:
                self.assertTrue(sync.check_mcp_example(assets, example([package, flag])))
            self.assertTrue(sync.check_mcp_example(assets, example([*flags, package])))
        self.assertFalse(sync.check_mcp_example(assets, example(["otro"])))
        self.assertFalse(sync.check_mcp_example("global/mcp_config.example.json",
                                                '{"mcpServers":{"otro":{"url":"https://example.org"}}}'))

    def test_registry(self):
        registry = "| REG-26 | texto |\n## REG-35 · Imagen\n## REG-36 · Scripts\n"
        self.assertFalse(sync.check_registry(registry))
        self.assertTrue(sync.check_registry(registry + "## REG-35 · Otro\n"))
        self.assertTrue(sync.check_registry(registry + "| \x60REG-26\x60 | otro |\n"))
        self.assertTrue(sync.check_registry(registry.replace("REG-36", "REG-35")))

    def test_registry_markdown(self):
        registry = "## REG-35 · Imagen\n## REG-36 · Scripts\n"
        for indent in (" ", "  ", "   "):
            self.assertTrue(sync.check_registry(registry + indent + "## REG-35 · Otro\n"))
            self.assertTrue(sync.check_registry(registry + indent + "| REG-36 | Otro |\n"))
        for fence in ("~~~", "\x60" * 3, "~~~~"):
            sample = f"  {fence}md\n## REG-35 · Ejemplo\n| REG-36 | otro |\n{fence}\n"
            self.assertFalse(sync.check_registry(sample + registry))
        self.assertFalse(sync.check_registry(registry + "    ## REG-35 · Código\n"))

    def test_fenced_lists_keep_following_content(self):
        registry = "## REG-35 · Imagen\n## REG-36 · Scripts\n"
        tail = "## REG-35 · Otra\n[Roto](ausente.md)\n"
        for prefix, width in [("- item\n\n  ", 2), ("1. tarea\n\n   ", 3),
                              ("- item\n  - subitem\n\n    ", 4), ("- ", 2)]:
            for fence in ("~~~", "\x60" * 3):
                with self.subTest(prefix=prefix, fence=fence):
                    pad = " " * width
                    sample = (prefix + fence + "md\n" + pad + "## REG-35 · Dentro\n"
                              + pad + "[Ejemplo](interno.md)\n" + pad + "  " + fence + "\n\n")
                    self.assertFalse(sync.check_registry(registry + sample))
                    self.assertEqual(sync.check_registry(registry + sample + tail),
                                     ["Identificador repetido: REG-35"])
                    stripped = sync.strip_fenced_code(sample + tail)
                    self.assertNotIn("interno.md", stripped)
                    self.assertTrue(stripped.endswith(tail))

    def test_fence_scope(self):
        self.assertEqual(sync.strip_fenced_code("~~~\n    ~~~\ninside\n~~~\nafter"), "after")
        self.assertTrue(sync.strip_fenced_code("- item\n  ~~~\n  demo\n\n## Outside").endswith("## Outside"))

    def test_thematic_break_before_fence(self):
        registry = "## REG-35 · Imagen\n## REG-36 · Scripts\n\n"
        tail = "## REG-35 · Otra\n[Roto](ausente.md)\n"
        for rule, fence in product(("- - -", "* * *", "---", "***", "_ _ _", "___"),
                                   ("~~~", "\x60" * 3)):
            for start, body, end in product(range(4), repeat=3):
                with self.subTest(rule=rule, fence=fence, indentation=(start, body, end)):
                    sample = (rule + "\n\n" + " " * start + fence + "md\n"
                              + " " * body + "example\n" + " " * end + fence + "\n\n")
                    self.assertEqual(sync.check_registry(registry + sample + tail),
                                     ["Identificador repetido: REG-35"])
                    result = sync.strip_fenced_code(sample + tail)
                    self.assertNotIn("example", result)
                    self.assertTrue(result.endswith(tail))

    def test_list_containing_a_thematic_break(self):
        for prefix in ("1. ", "- ", "- 1. "):
            with self.subTest(prefix=prefix):
                indent = " " * len(prefix)
                sample = (prefix + "* * *\n\n" + indent + "  ~~~md\n"
                          + indent + "inside\n" + indent + "  ~~~\n"
                          + indent + "  [Roto](ausente.md)\n")
                result = sync.strip_fenced_code(sample)
                self.assertNotIn("inside", result)
                self.assertIn("ausente.md", result)

    def test_unicode_spaces_do_not_close_fences(self):
        for space, fence in product(("\u00a0", "\u2009", "\u202f", "\u2028", "\u2029"), ("~~~", "\x60" * 3)):
            with self.subTest(space=repr(space), fence=fence):
                block = f"{fence}md\n{fence}{space}\ninside\n{fence}\n"
                self.assertEqual(sync.strip_fenced_code(block + "after"), "after")
        for ending in (" \n", "\t\r\n", "  \t \r", ""):
            with self.subTest(ending=repr(ending)):
                tail = "after" if ending else ""
                md = "~~~md\ninside\n~~~" + ending + tail
                self.assertEqual(sync.strip_fenced_code(md), tail)

    def test_final_header_rejects_candidate_labels(self):
        path = self.master / sync.R3
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.splitlines()[0],
                         "# NAUSCOPIO — Directivas IA V11.2.4 · OPS V1.8 · 21-12-2026")
        self.assertFalse(sync.check_portable(self.master, path))
        for label in ("RC1", "RC2", "RC3", "RC4", "RC5", "RC6", "RC30", "RC40", "RC50", "RC60", ""):
            with self.subTest(label=label):
                altered = text.replace("V11.2.4 ·", f"V11.2.4 {label} ·", 1)
                path.write_text(altered, encoding="utf-8")
                self.assertTrue(sync.check_portable(self.master, path))

    def test_common_without_workshop(self):
        (self.master / "docs/regresiones.md").write_text("## REG-35\n## REG-36\n", encoding="utf-8")
        self.assertFalse((self.master / "referencias-codex").exists())
        self.assertEqual(sync.main(["--master", str(self.master)]), 0)
        gov = self.master / sync.RULES[0]
        gov.write_text(sync.read_text(gov).replace("always_on", "model_decision"), encoding="utf-8")
        with patch("builtins.print"):
            self.assertEqual(sync.main(["--master", str(self.master)]), 1)

    def test_candidate_preflight_reads_proposal_without_git(self):
        root = Path(sync.__file__).resolve().parents[1]
        proposal = root / "entrada-propuesta.md"
        def malformed(path):
            return "# mal" if path == proposal else path.read_text(encoding="utf-8-sig")
        with patch.object(sync, "read_text", side_effect=malformed), \
                patch.object(sync, "candidate_checks", return_value=([], [])), \
                patch.object(sync.subprocess, "check_output", side_effect=AssertionError), patch("builtins.print"):
            self.assertEqual(sync.main(["--master", str(root), "--candidate"]), 1)

    def test_module_reads_are_local_to_each_run(self):
        args = ["--master", str(self.master), "--integrity"]
        with patch.object(sync, "read_text", wraps=sync.read_text) as read, \
                patch.object(sync.subprocess, "check_output", return_value=b""), patch("builtins.print"):
            for _ in range(2):
                read.reset_mock()
                sync.main(args)
                paths = [call.args[0] for call in read.call_args_list]
                self.assertEqual([paths.count(self.master / p) for p in sync.RULES], [1] * 5)

    def public_inventory(self, repo, *extra, omit=None):
        names = [f"examples/nauscopio/{file}" for file in (*sync.RULES, sync.R3)]
        names.append("profiles/chatgpt/Directivas-portables-R5.md")
        files = set(names) | {"README.md", *extra}
        files.discard(omit)
        tree = ["├── examples/", "│   └── nauscopio/", "│       ├── .agents/", "│       │   └── rules/"]
        tree += ["│       │       ├── " + p.name + "  # rule" for p in map(Path, names[:5]) if p.as_posix() != omit]
        if names[5] != omit:
            tree.append("│       └── " + sync.R3 + "  # portable")
        if names[6] != omit:
            tree += ["├── profiles/", "│   └── chatgpt/", "│       └── Directivas-portables-R5.md  # portable"]
        readme = repo / "README.md"
        readme.write_text(sync.read_text(readme).replace("repo/\n", "repo/\n" + "\n".join(tree) + "\n"), encoding="utf-8")
        self.assertCountEqual(sync.readme_inventory(sync.read_text(readme)), files)
        return patch.object(sync, "public_files", return_value=files)

    def test_public_unlisted_required_files(self):
        repo = self.root / "public"
        example = repo / "examples/nauscopio"
        shutil.copytree(self.master, example)
        profile = repo / "profiles/chatgpt"
        profile.mkdir(parents=True)
        shutil.copyfile(example / sync.R3, profile / "Directivas-portables-R5.md")
        for path in [example / name for name in (*sync.RULES, sync.R3)] + [profile / "Directivas-portables-R5.md"]:
            rel = path.relative_to(repo).as_posix()
            (repo / "README.md").write_text(
                "### Árbol completo de archivos\n<details>\n\x60\x60\x60text\nrepo/\n└── README.md  # root\n\x60\x60\x60\n</details>", encoding="utf-8")
            with self.subTest(path=rel), self.public_inventory(repo, omit=rel):
                errors, _ = sync.check_public(repo, self.master)
                self.assertTrue(any(rel in e for e in errors))

    def test_public_coherent_but_different_from_master(self):
        repo = self.root / "public"
        example = repo / "examples/nauscopio"
        shutil.copytree(self.master, example)
        profile = repo / "profiles/chatgpt"
        profile.mkdir(parents=True)
        shutil.copyfile(example / sync.R3, profile / "Directivas-portables-R5.md")
        (repo / "README.md").write_text(
            "### Árbol completo de archivos\n<details>\n\x60\x60\x60text\nrepo/\n└── README.md  # root\n\x60\x60\x60\n</details>", encoding="utf-8")
        (self.master / "docs/regresiones.md").write_text("## REG-35\n## REG-36\n", encoding="utf-8")
        args = ["--master", str(self.master), "--public", str(repo)]
        with self.public_inventory(repo), patch("builtins.print"):
            self.assertEqual(sync.main(args), 0)
            gov = example / sync.RULES[0]
            canonical = sync.read_text(gov)
            gov.write_text(canonical.replace("always_on", "model_decision"), encoding="utf-8")
            self.assertEqual(sync.main(args), 1)
            gov.write_text(canonical, encoding="utf-8")
            for path in (example / sync.RULES[1], example / sync.R3, profile / "Directivas-portables-R5.md"):
                path.write_bytes(path.read_bytes().replace(b"nauscopio-audit-code", b"otra-redaccion"))
            self.assertEqual(sync.check_public(repo), ([], []))
            self.assertEqual(sync.main(args), 1)

    def test_candidate(self):
        import json
        root = self.root / "candidate"
        def write(name, text):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        for name in sync.CANDIDATE_FILES:
            write(name, f"---\nname: {Path(name).parent.name}\ndescription: Prueba\n---\n")
        write("entrada-original.md", "V11.2.4 V1.0.2 V1.8 " + " ".join(sync.MODULES))
        prefix = "referencias-codex/"
        write(prefix + "nauscopio-SKILL.md.txt", "---\nname: nauscopio\n---")
        config = prefix + "codex-config.toml.txt"
        write(config, 'developer_instructions = "Prueba"')
        commands = [{"type": "command", "command": "fixture", "timeout": 8}]
        events = {k: [{"matcher": "*", "hooks": commands}] for k in sync.EVENTS}
        write(prefix + "codex-hooks.json.txt", json.dumps({"hooks": events}))
        stop = prefix + "agents-hooks.json.txt"
        write(stop, json.dumps({"nauscopio-stop-check": {"enabled": False, "Stop": commands}}))
        notes = []
        self.assertEqual(sync.candidate_checks(root, notes), ([], []))
        self.assertIn("deshabilitado", notes[0])
        write(config, 'developer_instructions = 1')
        write(stop, '{"nauscopio-stop-check":{"enabled":false}}')
        events["PreToolUse"] = []
        write(prefix + "codex-hooks.json.txt", json.dumps({"hooks": events}))
        write("entrada-original.md", "obsoleta")
        (root / sync.CANDIDATE_FILES[0]).unlink()
        errors, missing = sync.candidate_checks(root)
        self.assertFalse(missing)
        for label in ("Inventario", "Entrada", "codex-config", "codex-hooks", "agents-hooks"):
            self.assertTrue(any(label in msg for msg in errors), label)

    def test_exact_parity(self):
        self.assertEqual(sync.check_mirror(self.master, self.mirror), ([], []))

    def test_changed_mirror(self):
        (self.mirror / "DESIGN.md").write_text("different", encoding="utf-8")
        errors, incomplete = sync.check_mirror(self.master, self.mirror)
        self.assertTrue(errors)
        self.assertFalse(incomplete)

    def test_missing_mirror(self):
        (self.mirror / "DESIGN.md").unlink()
        errors, incomplete = sync.check_mirror(self.master, self.mirror)
        self.assertFalse(errors)
        self.assertTrue(incomplete)

    def test_portable_missing_rule(self):
        path = self.master / sync.R3
        path.write_text(sync.HEADER + "# Gobernanza e Invariantes\n", encoding="utf-8")
        self.assertTrue(sync.check_portable(self.master, path))

    def test_inventory(self):
        s = ("### Árbol completo de archivos\n\n<details>\n"
             "\x60\x60\x60text\nrepo/\n├── README.md  # root\n"
             "└── folder/\n    └── a.txt  # fixture\n\x60\x60\x60\n</details>")
        self.assertEqual(sync.readme_inventory(s), ["README.md", "folder/a.txt"])

    def test_inventory_rejects_bad_tree(self):
        s = ("### Árbol completo de archivos\n<details>\n"
             "\x60\x60\x60text\nrepo/\n    └── a.txt  # orphan\n\x60\x60\x60\n</details>")
        with self.assertRaises(ValueError):
            sync.readme_inventory(s)

    def test_public_inventory_rejects_missing_non_markdown(self):
        repo = self.root / "public"
        example = repo / "examples/nauscopio"
        shutil.copytree(self.master, example)
        profile = repo / "profiles/chatgpt"
        profile.mkdir(parents=True)
        shutil.copyfile(example / sync.R3, profile / "Directivas-portables-R5.md")
        (repo / "README.md").write_text(
            "### Árbol completo de archivos\n<details>\n"
            "\x60\x60\x60text\nrepo/\n├── README.md  # root\n"
            "└── gone.py  # fixture\n\x60\x60\x60\n</details>", encoding="utf-8")
        with self.public_inventory(repo, "gone.py"):
            errors, incomplete = sync.check_public(repo)
        self.assertIn("Archivo inventariado ausente o no regular: gone.py", errors)
        self.assertFalse(incomplete)

    def test_public_rejects_link_to_gitignored_local_file(self):
        repo = self.root / "public_ignored"
        example = repo / "examples/nauscopio"
        shutil.copytree(self.master, example)
        profile = repo / "profiles/chatgpt"
        profile.mkdir(parents=True)
        shutil.copyfile(example / sync.R3, profile / "Directivas-portables-R5.md")
        (repo / "secret.md").write_text("local only", encoding="utf-8")
        (repo / "README.md").write_text(
            "Ver [secreto](secret.md)\n\n"
            "### Árbol completo de archivos\n<details>\n"
            "\x60\x60\x60text\nrepo/\n└── README.md  # root\n\x60\x60\x60\n</details>", encoding="utf-8")
        with self.public_inventory(repo):
            errors, incomplete = sync.check_public(repo)
        self.assertIn("Enlace local fuera del inventario público: README.md", errors)
        self.assertFalse(incomplete)

    def test_public_handles_angle_brackets_titles_and_ignores_code_fences(self):
        repo = self.root / "public_md"
        example = repo / "examples/nauscopio"
        shutil.copytree(self.master, example)
        profile = repo / "profiles/chatgpt"
        profile.mkdir(parents=True)
        shutil.copyfile(example / sync.R3, profile / "Directivas-portables-R5.md")
        (repo / "guia.md").write_text("# Guia\n", encoding="utf-8")
        (repo / "README.md").write_text(
            '[Guia](<guia.md>) y [Guia2](guia.md "Titulo")\n\n'
            '````markdown\n```text\n[Ejemplo anidado](no-existe-1.md)\n```\n````\n\n'
            '~~~\n[Ejemplo tilde](no-existe-2.md)\n~~~\n\n'
            '```\n```\n\n'
            "### Árbol completo de archivos\n<details>\n"
            "\x60\x60\x60text\nrepo/\n├── README.md  # root\n"
            "└── guia.md  # doc\n\x60\x60\x60\n</details>", encoding="utf-8")
        with self.public_inventory(repo, "guia.md"):
            errors, incomplete = sync.check_public(repo)
        self.assertEqual(errors, [])
        self.assertFalse(incomplete)

    def test_public_detects_broken_angle_bracket_title_and_post_fence_links(self):
        repo = self.root / "public_md_broken"
        example = repo / "examples/nauscopio"
        shutil.copytree(self.master, example)
        profile = repo / "profiles/chatgpt"
        profile.mkdir(parents=True)
        shutil.copyfile(example / sync.R3, profile / "Directivas-portables-R5.md")
        (repo / "README.md").write_text(
            '````markdown\n```text\n[Dentro](ignorado.md)\n```\n````\n'
            '- item\n\n  ~~~md\n  [Interno](interno.md)\n    ~~~\n\n'
            '- - -\n\n  ~~~md\nexample\n  ~~~\n\n'
            '[Roto1](<ausente1.md>) y [Roto2](ausente2.md "Titulo")\n\n'
            "### Árbol completo de archivos\n<details>\n"
            "\x60\x60\x60text\nrepo/\n└── README.md  # root\n\x60\x60\x60\n</details>", encoding="utf-8")
        with self.public_inventory(repo):
            errors, incomplete = sync.check_public(repo)
        self.assertEqual(errors.count("Enlace local sin destino: README.md"), 2)
        self.assertFalse(incomplete)


if __name__ == "__main__":
    unittest.main()
