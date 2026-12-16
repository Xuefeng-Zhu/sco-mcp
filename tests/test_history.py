"""Regression checks for the synthetic indoor history, independent of SCO."""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from humidity import summarize

SITE = {"LOC-WARE-001"}
TODAY = date(2026, 12, 11)


class TestHistory(unittest.TestCase):
    def test_priority(self):
        rows = summarize(TODAY, 75, SITE)
        self.assertEqual([r["high_days"] for r in rows], [8, 5, 1])
        self.assertEqual(sum(r["days"] for r in rows), 63)
        self.assertEqual((rows[0]["zone"], rows[0]["peak"]), ("Receiving dock", 86))
        self.assertEqual([r["high_days"] for r in summarize(TODAY, 86, SITE)], [0, 0, 0])
        self.assertEqual(summarize(TODAY, 75, {"other"}), [])

    def test_window(self):
        self.assertEqual(summarize(date(2026, 11, 20), 75, SITE), [])
        self.assertEqual(summarize(date(2027, 1, 1), 75, SITE), [])
        self.assertEqual(summarize(date(2026, 11, 21), 75, SITE)[0]["last_day"], "2026-11-20")
        self.assertEqual(summarize(date(2026, 12, 12), 75, SITE)[0]["days"], 20)


if __name__ == "__main__":
    unittest.main(verbosity=2)
