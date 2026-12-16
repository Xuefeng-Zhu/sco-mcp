"""Deterministic provider tests. No network, clock or IRIS needed."""
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from forecast_feed import live_week, open_meteo

SITE = "LOC-WARE-001"
COORDS = "40.264070, -76.795410"
NOW = datetime(2026, 12, 16, 13, tzinfo=timezone.utc)
METRIC = "relative_humidity_2m_max"


class OpenMeteo(unittest.TestCase):
    def setUp(self):
        self.days = [f"2026-12-{day}" for day in range(16, 23)]
        self.data = {"timezone":"America/New_York", "daily_units":{METRIC:"%"},
                     "daily":{"time": self.days, METRIC:[100, 76, 75, 50, 40, 20, 0]}}

    def call(self):
        self.opener = Mock(return_value=BytesIO(json.dumps(self.data).encode()))
        return open_meteo(SITE, COORDS, self.days[0], opener=self.opener)

    def test_warehouse_local_maxima(self):
        rows = self.call()
        self.assertEqual(rows[2], (SITE, "2026-12-18", 75))
        url = urlsplit(self.opener.call_args.args[0])
        self.assertEqual((url.scheme, url.netloc, url.path), ("https", "api.open-meteo.com", "/v1/forecast"))
        self.assertEqual(parse_qs(url.query), {"latitude":["40.26407"], "longitude":["-76.79541"],
                         "daily":[METRIC], "timezone":["America/New_York"], "forecast_days":["7"]})

    def test_reject_incomplete_or_invalid_response(self):
        values = self.data["daily"][METRIC]
        for bad in (values[:-1], values+[55], values[:-1]+[None], values[:-1]+[101]):
            self.data["daily"][METRIC] = bad
            with self.assertRaises(ValueError):
                self.call()
        self.data["daily"][METRIC] = values
        self.data["daily"]["time"] = self.days[:-1]+[self.days[0]]
        with self.assertRaises(ValueError):
            self.call()
        self.data["daily"]["time"] = self.days
        self.data["daily_units"][METRIC] = "mm"
        with self.assertRaises(ValueError):
            self.call()

    def test_cache_expiry_and_midnight(self):
        fetch = Mock(return_value=self.call())
        first = live_week(None, SITE, COORDS, NOW, fetch)
        live_week(first, SITE, COORDS, NOW+timedelta(minutes=29), fetch)
        fetch.assert_called_once()
        live_week(first, SITE, COORDS, NOW+timedelta(minutes=30), fetch)
        self.assertEqual(fetch.call_count, 2)
        midnight = NOW.replace(day=17, hour=5)
        late = live_week(None, SITE, COORDS, midnight-timedelta(minutes=1), fetch)
        live_week(late, SITE, COORDS, midnight, fetch)
        fetch.assert_called_with(SITE, COORDS, "2026-12-17")
        self.assertEqual(fetch.call_count, 4)

    def test_failure_does_not_masquerade_as_live(self):
        fetch = Mock(side_effect=[TimeoutError(), self.call()])
        failed = live_week(None, SITE, COORDS, NOW, fetch)
        self.assertEqual(failed["status"], "unavailable")
        self.assertNotIn("rows", failed)
        self.assertEqual(live_week(failed, SITE, COORDS, NOW, fetch), failed)
        recovered = live_week(failed, SITE, COORDS, NOW+timedelta(minutes=1), fetch)
        self.assertEqual(recovered["status"], "ok")
        self.assertEqual(len(recovered["rows"]), 7)
