"""Synthetic configuration parity fixtures."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import shutil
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
                body = "# Gobernanza e Invariantes" if rel == sync.RULES[0] else "# " + rel
                p.write_text(body + "\n", encoding="utf-8")
            bodies = [sync.module_body(sync.read_text(root / name)) for name in sync.RULES]
            portable = "# Portable\n\n" + "\n\n---\n\n".join(bodies) + "\n"
            (root / (sync.R3 if root == self.master else sync.R5)).write_text(portable, encoding="utf-8")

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
        path.write_text("# Portable\n\n# Gobernanza e Invariantes\n", encoding="utf-8")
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
        with patch.object(sync, "public_files", return_value={"README.md", "gone.py"}):
            errors, incomplete = sync.check_public(repo)
        self.assertIn("Archivo inventariado ausente o no regular: gone.py", errors)
        self.assertFalse(incomplete)


if __name__ == "__main__":
    unittest.main()
