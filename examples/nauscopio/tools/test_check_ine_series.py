"""Regresiones sin red de la Contabilidad Regional de España (REG-32–34)."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import check_ine_series as check


# Extracto de INE 82000 y 82002 para 2025. El orden reproduce una colisión de códigos territoriales.
EMP = """Comunidades y Ciudades Autónomas y Provincias;Magnitud;Periodo;Total
10 COMUNITAT VALENCIANA;Empleo total (miles de personas);2025;2.289
03 Alicante/Alacant;Empleo total (miles de personas);2025;807,3
12 Castellón/Castelló;Empleo total (miles de personas);2025;270,5
46 Valencia/València;Empleo total (miles de personas);2025;1.211,2
10 Cáceres;Empleo total (miles de personas);2025;154,1
"""
HRS = """Comunidades y Ciudades Autónomas;Magnitud;Periodo;Total
10 Comunitat Valenciana;Horas totales (miles de horas);2025;3.726.836,9
"""
SERIES = """Territorio;Año;Ocupación miles de personas;Horas en miles
C. Valenciana;2025;2289;3726836,9
"""


class RegionalChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def verify(self, code, message, emp=EMP, hrs=HRS, series=None, extra=()):
        args = ["--territorio", "10 Comunitat Valenciana", "--desde", "2025",
                "--hasta", "2025", *extra]
        for flag, text in (("empleo", emp), ("horas", hrs), ("serie", series)):
            if flag == "serie" and text is None:
                continue
            path = self.root / (flag + ".csv")
            if text is not None:
                path.write_text(text, encoding="utf-8-sig")
            args.extend(["--" + flag, str(path)])
        log = StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            actual = check.main(args)
        self.assertEqual(actual, code, log.getvalue())
        self.assertIn(message, log.getvalue())
        return log.getvalue()

    def test_consecutive_years_reuse_only_the_territory(self):
        from unittest.mock import patch

        path = self.root / "empleo.csv"
        header, first, other, *_ = EMP.splitlines()
        second = first.replace("2025", "2024").replace("2.289", "2.000")
        rows = [header, first, second, other]
        path.write_text("\n".join(rows), encoding="utf-8")
        with patch.object(check, "valid_label", wraps=check.valid_label) as label:
            data = check.read_series(path, check.EMP)
            self.assertEqual(label.call_count, 2)
        self.assertEqual(data[("10 comunitat valenciana", 2024)], 2000)
        self.assertEqual(data[("10 comunitat valenciana", 2025)], 2289)
        for row, error in ((first, "REG-33"), (other.replace("2025", "2024").replace("807,3", "x"), "REG-34"),
                           (other.replace("2025", "abc"), "REG-32")):
            path.write_text("\n".join([*rows, row]), encoding="utf-8")
            with self.assertRaisesRegex(check.Invalid, error):
                check.read_series(path, check.EMP)

    def test_exact_name_in_either_order(self):
        header, *rows = EMP.splitlines()
        for order in (rows, rows[::-1]):
            self.verify(0, "Sumas provinciales: 1", emp="\n".join([header, *order]),
                        series=SERIES)

    def test_other_names_with_same_codes_stay_separate(self):
        for region, province in [("09 Cataluña", "09 Burgos"),
                                 ("13 Madrid, Comunidad de", "13 Ciudad Real"),
                                 ("16 País Vasco", "16 Cuenca")]:
            self.assertNotEqual(check.key(region), check.key(province))
        self.assertEqual(check.key(" 09  CATALUN\u0303A"), check.key("09 Cataluña"))
        self.assertNotEqual(check.key("09 Cataluna"), check.key("09 Cataluña"))

    def test_absent_community_is_not_filled_by_province(self):
        self.verify(2, "REG-32", emp=EMP.replace(EMP.splitlines()[1], ""))

    def test_prefix_alone_is_invalid(self):
        self.verify(1, "REG-32", emp=EMP.replace("10 COMUNITAT VALENCIANA", "10"))

    def test_duplicate_keys_even_when_values_match(self):
        for name, text, line in [("emp", EMP, 1), ("hrs", HRS, 1), ("series", SERIES, 1)]:
            with self.subTest(name):
                self.verify(1, "REG-33", **{name: text + text.splitlines()[line] + "\n"})

    def test_normalised_conflict(self):
        self.verify(1, "REG-33", emp=EMP +
                    "  10   Comunitat Valenciana ;Empleo total (miles de personas);2025;154,1\n")

    def test_duplicate_headers(self):
        self.verify(1, "REG-33", series=SERIES.replace("Año", "Territorio"))

    def test_alias_collision_in_request(self):
        self.verify(1, "REG-33", extra=("--territorio", "10 COMUNITAT VALENCIANA"))

    def test_export_full_name_and_alias_share_a_key(self):
        full = SERIES.replace("C. Valenciana", "10 Comunitat Valenciana")
        self.verify(0, "CSV del informe: incluido", series=full)
        wrong = full.replace("2289", "154,1").splitlines()[1]
        header, good = SERIES.splitlines()
        for order in ((wrong, good), (good, wrong)):
            self.verify(1, "REG-33", series="\n".join([header, *order]))

    def test_uncatalogued_short_name_is_ambiguous(self):
        row = SERIES.splitlines()[1].replace("C. Valenciana", "Valencia")
        self.verify(1, "REG-32", series=SERIES + row)

    def test_caceres_in_published_series(self):
        report = self.verify(1, "empleo 154.1 frente a 2289",
                             series=SERIES.replace("2289", "154,1"))
        self.assertIn("24184.54 h/ocupado", report)

    def test_plausible_but_wrong_export(self):
        self.verify(1, "REG-34", series=SERIES.replace("2289", "2290"))
        self.verify(1, "REG-34", series=SERIES.replace("3726836,9", "3726836,8"))

    def test_provinces_missing_or_mismatched(self):
        self.verify(2, "faltan provincias", emp=EMP.replace(EMP.splitlines()[2], ""))
        self.verify(1, "suma provincial", emp=EMP.replace("807,3", "807,6"))
        self.verify(0, "Sumas provinciales: 1", emp=EMP.replace("807,3", "807,5"))

    def test_interval_and_calendar_are_different(self):
        self.verify(1, "intervalo de revisión", extra=("--min-horas", "1700"))
        self.verify(1, "8760", hrs=HRS.replace("3.726.836,9", "20.100.000"),
                    extra=("--max-horas", "9999"))
        self.assertIsNone(check.annual_hours(1, 8784, 2024, 0, 9000))
        self.assertIn("8760", check.annual_hours(1, 8784, 2025, 0, 9000))

    def test_unavailable_source_or_year(self):
        self.verify(2, "incompleta", hrs=None)
        self.verify(2, "incompleta", hrs=HRS.replace("2025", "2024"))
        self.verify(2, "ausente", hrs=HRS.replace("3.726.836,9", ".."))
        self.verify(2, "falta C. Valenciana", series=SERIES.splitlines()[0])

    def test_units_numbers_and_columns(self):
        for bad in ["0", "-1", "3,72,8", "NaN", "1.2", "1;2"]:
            with self.subTest(bad):
                self.verify(1, "no positivos" if bad in ("0", "-1") else "inválidos",
                            hrs=HRS.replace("3.726.836,9", bad))
        self.verify(1, "REG-34", hrs=HRS.replace("miles de horas", "horas"))
        self.verify(1, "REG-32", emp=EMP.replace(" y Provincias", ""))

    def test_requested_territory_cannot_be_ignored(self):
        self.verify(2, "09 Cataluña", extra=("--territorio", "09 Cataluña"))


if __name__ == "__main__":
    unittest.main()
