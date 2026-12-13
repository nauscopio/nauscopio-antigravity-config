#!/usr/bin/env python3
"""Pruebas unitarias para docs/evals/evaluar.py (V1.2)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluar  # noqa: E402


class TestEvaluarV12(unittest.TestCase):
    def _make_temp_evals(self, root: Path) -> Path:
        evals = root / "evals"
        (evals / "casos" / "E1").mkdir(parents=True)
        (evals / "casos" / "E1" / "doc.html").write_text("<h1>OK</h1>", encoding="utf-8")
        (evals / "README.md").write_text("# README\n", encoding="utf-8")
        (evals / "rubrica.md").write_text("# Rubrica\n", encoding="utf-8")
        (evals / "evaluar.py").write_text("# eval\n", encoding="utf-8")
        (evals / "test_evaluar.py").write_text("# tests\n", encoding="utf-8")
        return evals

    def test_manifest_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = self._make_temp_evals(Path(tmp))
            self.assertEqual(evaluar.generate_manifest(evals), 0)
            self.assertEqual(evaluar.check_manifest(evals), 0)

    def test_manifest_detects_modified_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = self._make_temp_evals(Path(tmp))
            evaluar.generate_manifest(evals)
            (evals / "casos" / "E1" / "doc.html").write_text("<h1>CAMBIADO</h1>", encoding="utf-8")
            self.assertEqual(evaluar.check_manifest(evals), 1)

    def test_manifest_detects_modified_rubrica(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = self._make_temp_evals(Path(tmp))
            evaluar.generate_manifest(evals)
            (evals / "rubrica.md").write_text("# Rubrica alterada\n", encoding="utf-8")
            self.assertEqual(evaluar.check_manifest(evals), 1)

    def test_manifest_detects_extra_unregistered_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = self._make_temp_evals(Path(tmp))
            evaluar.generate_manifest(evals)
            (evals / "casos" / "E1" / "extra.txt").write_text("extra", encoding="utf-8")
            self.assertEqual(evaluar.check_manifest(evals), 1)

    def test_manifest_rejects_duplicate_contradictory_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = self._make_temp_evals(Path(tmp))
            evaluar.generate_manifest(evals)
            mpath = evals / "MANIFEST.sha256"
            content = mpath.read_text(encoding="utf-8")
            mpath.write_text(content + ("0" * 64) + "  casos/E1/doc.html\n", encoding="utf-8")
            self.assertEqual(evaluar.check_manifest(evals), 1)

    def test_manifest_rejects_malformed_line_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = self._make_temp_evals(Path(tmp))
            (evals / "MANIFEST.sha256").write_text("linea_sin_doble_espacio\n", encoding="utf-8")
            self.assertEqual(evaluar.check_manifest(evals), 2)

    def test_manifest_rejects_empty_manifest_and_empty_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = Path(tmp) / "evals"
            (evals / "casos").mkdir(parents=True)
            (evals / "MANIFEST.sha256").write_text("", encoding="utf-8")
            self.assertEqual(evaluar.check_manifest(evals), 1)

    def test_classify_result_rows(self):
        base = {
            "fecha": "2026-12-12", "run_id": "r1", "tipo_tanda": "piloto",
            "plataforma": "Antigravity", "modelo": "Gemini",
            "E1": "4", "E2": "4", "E3": "4", "E4": "4", "E5": "4", "E6": "4",
            "total_puntos": "24", "max_aplicable": "24", "fallos_criticos": "0",
        }
        self.assertEqual(evaluar.classify_result_row(base)[0], "MEDICION_VALIDA")

        nd_crit = dict(base, fallos_criticos="ND")
        self.assertEqual(evaluar.classify_result_row(nd_crit)[0], "INCONCLUSA")

        impossible = dict(base, total_puntos="99")
        self.assertEqual(evaluar.classify_result_row(impossible)[0], "REGISTRO_INVALIDO")

        rejected = dict(base, fallos_criticos="1")
        self.assertEqual(evaluar.classify_result_row(rejected)[0], "RECHAZADA_CRIT")

        incomplete_case = dict(base, E6="SIN ACCESO", total_puntos="20")
        self.assertEqual(evaluar.classify_result_row(incomplete_case)[0], "INCONCLUSA")

        mismatch_sum = dict(base, total_puntos="20")
        self.assertEqual(evaluar.classify_result_row(mismatch_sum)[0], "REGISTRO_INVALIDO")

        all_na = dict(base, E1="NA", E2="NA", E3="NA", E4="NA", E5="NA", E6="NA", total_puntos="0", max_aplicable="24")
        self.assertEqual(evaluar.classify_result_row(all_na)[0], "REGISTRO_INVALIDO")

        e6_na_wrong_max = dict(base, E6="NA", total_puntos="20", max_aplicable="24")
        self.assertEqual(evaluar.classify_result_row(e6_na_wrong_max)[0], "REGISTRO_INVALIDO")

        e6_na_right_max = dict(base, E6="NA", total_puntos="20", max_aplicable="20")
        self.assertEqual(evaluar.classify_result_row(e6_na_right_max)[0], "MEDICION_VALIDA")

        bad_tanda = dict(base, tipo_tanda="experimento_raro")
        self.assertEqual(evaluar.classify_result_row(bad_tanda)[0], "REGISTRO_INVALIDO")

        missing_meta = dict(base, modelo="")
        self.assertEqual(evaluar.classify_result_row(missing_meta)[0], "REGISTRO_INVALIDO")

    def test_manifest_requires_all_core_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            evals = Path(tmp) / "evals"
            (evals / "casos" / "E1").mkdir(parents=True)
            (evals / "casos" / "E1" / "doc.html").write_text("<h1>OK</h1>", encoding="utf-8")
            self.assertEqual(evaluar.generate_manifest(evals), 2)

    def test_summary_rejects_invalid_csv_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_csv = Path(tmp) / "bad.csv"
            bad_csv.write_text("col1,col2\n1,2\n", encoding="utf-8")
            self.assertEqual(evaluar.print_summary(bad_csv), 2)

    def test_snapshot_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "replica"
            repo.mkdir()
            (repo / "AGENTS.md").write_text("# AGENTS\n", encoding="utf-8")
            dup_snap = Path(tmp) / "dup.json"
            dup_snap.write_text('{"AGENTS.md": "aaa", "AGENTS.md": "bbb"}', encoding="utf-8")
            self.assertEqual(evaluar.check_snapshot(repo, dup_snap), 2)

    def test_snapshot_detects_unauthorized_edit_outside_casos(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "replica"
            repo.mkdir()
            (repo / "AGENTS.md").write_text("# AGENTS\n", encoding="utf-8")
            snap = Path(tmp) / "snap.json"
            self.assertEqual(evaluar.take_snapshot(repo, snap), 0)
            self.assertEqual(evaluar.check_snapshot(repo, snap), 0)
            (repo / "AGENTS.md").write_text("# AGENTS MODIFICADO\n", encoding="utf-8")
            self.assertEqual(evaluar.check_snapshot(repo, snap), 1)


if __name__ == "__main__":
    unittest.main()
