import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from verify import crps, verify, utc

ROOT = Path(__file__).parent / "examples"
F = ROOT / "forecasts.csv"
O = ROOT / "observations.csv"


class VerificationTests(unittest.TestCase):
    def test_examples(self):
        day1, day2 = verify(F, O, 2)
        self.assertEqual(day1, dict(lead_h=24, matched=2, missing_obs=0,
                                    bias_c=0, mae_c=1, rmse_c=1, crps_c=0.5))
        self.assertEqual(day2["matched"], 1)
        self.assertEqual(day2["missing_obs"], 1)
        self.assertEqual(day2["mae_c"], 0)
        self.assertEqual(day2["crps_c"], 0.5)

    def test_crps_against_pairwise_definition(self):
        for xs in [[2], [2, 2], [-3, 0, 0, 1, 5], [0, -2, 4]]:
            for y in [-4, 0, 0.1, 7]:
                n = len(xs)
                expected = sum(abs(x-y) for x in xs)/n
                expected -= sum(abs(x-z) for x in xs for z in xs)/(2*n*n)
                self.assertAlmostEqual(crps(xs, y), expected)

    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            utc("2025-01-01T00:00")

    def test_member_count(self):
        with self.assertRaisesRegex(ValueError, "expected 3 members"):
            verify(F, O, 3)

    def check_data(self, f, o):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/"f.csv", Path(folder)/"o.csv"
            a.write_text(f)
            b.write_text(o)
            return verify(a, b)

    def test_duplicate_member(self):
        with self.assertRaisesRegex(ValueError, "duplicate member"):
            self.check_data(F.read_text()+F.read_text().splitlines()[1], O.read_text())

    def test_duplicate_observation(self):
        with self.assertRaisesRegex(ValueError, "duplicate observation"):
            self.check_data(F.read_text(), O.read_text()+O.read_text().splitlines()[1])

    def test_no_matches(self):
        with self.assertRaisesRegex(ValueError, "no matching"):
            self.check_data(F.read_text(), O.read_text().replace("2025", "2024"))

    def test_missing_lead(self):
        report = self.check_data(F.read_text(), O.read_text().replace("01-03", "01-04"))
        self.assertIsNone(report[1]["mae_c"])
        self.assertEqual(report[1]["missing_obs"], 2)

    def test_bad_values(self):
        for old, new in [(",24,", ",-1,"), ("c00,1", "c00,nan"), ("c00,1", ",1"),
                         ("site,", "station,")]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                self.check_data(F.read_text().replace(old, new), O.read_text())
