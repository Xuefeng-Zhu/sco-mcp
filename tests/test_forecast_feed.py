"""Pure checks for the SCO pipeline source, including malformed HTTP replies."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from forecast_feed import collect, read_week

TODAY = "2026-12-11"
SITE = "LOC-WARE-001"


class ForecastFeed(unittest.TestCase):
    def test_order_and_multiple_warehouses(self):
        rows = collect("builtin", TODAY, [SITE, "OTHER"])
        self.assertEqual(len(rows), 14)
        self.assertEqual(rows[1], (SITE, "2026-12-12", 75))
        self.assertEqual(rows[3], (SITE, "2026-12-14", 89))
        self.assertEqual(rows, collect("builtin", TODAY, ["OTHER", SITE],
                                       lambda *args: reversed(read_week(*args))))

    def test_whole_week_or_nothing(self):
        sample = read_week("builtin", TODAY, SITE)
        for bad in [sample[:-1], sample + sample[:1], [],
                    [{**sample[0], "day": "2026-12-18"}] + sample[1:],
                    [{**sample[0], "location": "OTHER"}] + sample[1:]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                collect("mock", TODAY, [SITE], lambda *_: bad)
        with self.assertRaises(ValueError):
            collect("mock", TODAY, [])

    def test_percent_bounds(self):
        sample = read_week("builtin", TODAY, SITE)
        for invalid in (-1, 101, 0.5, True, "85", None):
            sample[-1]["humidity"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                collect("mock", TODAY, [SITE], lambda *_: sample)


if __name__ == "__main__":
    unittest.main()
