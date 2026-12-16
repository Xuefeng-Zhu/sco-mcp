"""Black-box unittests, using the pinned snapshot and default settings."""
import base64
import csv
import json
import os
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:52773/rush/api/"


def source(name):
    with (ROOT / ".runtime/data/dataset" / (name+".csv")).open() as stream:
        yield from csv.DictReader(stream)


def authenticated(url):
    auth = "superuser:"+os.getenv("SCO_PASSWORD","SYS")
    headers = {"Authorization":"Basic "+base64.b64encode(auth.encode()).decode()}
    return Request(url, headers=headers)


def fetch(action, **params):
    request = authenticated(BASE+action+"?"+urlencode(params))
    with urlopen(request,timeout=15) as response:
        assert response.status == 200
        return response.headers.get_content_type(), response.read().decode()


def api(action, **params):
    mime, body = fetch(action, **params)
    assert mime == "application/json"
    return json.loads(body)


class TestWarehouse(unittest.TestCase):
    def test_docs(self):
        spec = api("openapi.json")
        # Keep the host smoke test dependency-free. Run full OAS validation when installed.
        try:
            from openapi_spec_validator import validate
        except ModuleNotFoundError as exc:
            if exc.name != "openapi_spec_validator":
                raise
        else:
            validate(spec)
        self.assertRegex(spec["openapi"], r"^3\.0\.\d+$")
        self.assertTrue(spec["info"]["version"] and spec["info"]["title"])
        self.assertEqual(spec["servers"][0]["url"], "/rush/api")
        self.assertEqual(spec["components"]["securitySchemes"]["basicAuth"],
                         {"type":"http", "scheme":"basic"})
        self.assertEqual(spec["security"], [{"basicAuth":[]}])
        source_text = (ROOT / "src/Rush/API.cls").read_text()
        routes = ET.fromstring(source_text[source_text.index("<Routes>"):source_text.index("</Routes>")+9])
        expected = {(r.get("Url")[4:], r.get("Method").lower()) for r in routes
                    if r.get("Url").startswith("/api/") and r.get("Url") not in
                    {"/api/docs", "/api/docs/", "/api/openapi.json"}}
        self.assertEqual(expected, {(path, method) for path, item in spec["paths"].items()
                                    for method in item})
        for path, method in expected:
            operation = spec["paths"][path][method]
            self.assertEqual(operation["operationId"], path[1:])
            responses = operation["responses"]
            self.assertIn("401", responses)
            schema = responses["200"]["content"]["application/json"]["schema"]
            self.assertIn("today", schema["required"])
        for url in ("docs", "docs/"):
            mime, html = fetch(url)
            self.assertEqual(mime, "text/html")
            self.assertIn("SwaggerUIBundle", html)
            self.assertIn("openapi.json", html)
        params = spec["paths"]["/next_lot"]["get"]["parameters"]
        self.assertIsNotNone(api("next_lot", **{p["name"]:p["example"] for p in params})["lot"])
        with self.assertRaises(HTTPError) as exc:
            urlopen(BASE+"openapi.json", timeout=15)
        self.assertEqual(exc.exception.code, 401)

    def test_priorities(self):
        result = api("do_this_first")
        self.assertEqual(result["actions"], [
            "Call Cocoa Ridge Chocolatiers to confirm 440 packs of PART001 (23 orders at stake)",
            "Review 410 PART010 units expiring 2026-12-12",
            "Check LOC-WARE-001 on 2026-12-14 (89% RH)",
        ])
        self.assertEqual(result, api("do_this_first"))

    def test_day_21_rejected_even_after_midnight(self):
        # PART004 has an in-stock lot expiring Jan 1 at 11:05.
        result = api("next_lot",product="PART004",today="2026-12-11")
        self.assertEqual(result["excluded_through"],"2027-01-01")
        self.assertEqual(result["lot"]["expiry"],"2027-01-04")
        self.assertEqual(result["lot"]["quantity"],93)

    def test_day_22_eligible(self):
        lot = api("next_lot",product="PART004",location="LOC-WARE-001",today="2026-12-10")["lot"]
        self.assertEqual(lot["expiry"],"2027-01-01")
        self.assertEqual(lot["id"],"d205327a-20e4-4eb7-a7a7-1fb601614e7a")

    def test_missing_location_and_expired(self):
        self.assertIsNone(api("next_lot",product="PART004",location="NONE")["lot"])
        self.assertIsNone(api("next_lot",product="PART004",today="2029-01-01")["lot"])

    def test_bad_input(self):
        for p in ({"product":"PART004","today":"2026-02-29"},{}):
            with self.assertRaises(HTTPError) as exc:
                api("next_lot",**p)
            self.assertEqual(exc.exception.code,400)

    def test_snapshot_picks_against_csv(self):
        lots = list(source("productInventory"))
        cutoff = date(2026,12,11)+timedelta(days=21)
        for code in sorted({lot["ProductId"] for lot in lots}):
            eligible = [(r["ExpirationDate"],r["id"]) for r in lots if r["ProductId"] == code
                        and float(r["Quantity"])>0 and date.fromisoformat(r["ExpirationDate"][:10])>cutoff]
            found = api("next_lot",product=code)["lot"]
            self.assertEqual(found and found["id"],min(eligible)[1] if eligible else None,code)

    def test_supplier_kpi(self):
        orders = {r["ID"]:r["SupplierId"] for r in source("purchaseOrders")}
        links = {(r["ShipmentId"],orders[r["OrderId"]]) for r in source("supplyShipmentLines")}
        received, on_time = Counter(), Counter()
        for r in source("supplyShipments"):
            supplier = r["SupplierId"]
            if r["DeliveryDate"] and (r["ID"],supplier) in links:
                received[supplier] += 1
                on_time[supplier] += r["DeliveryDate"] <= r["CommittedDeliveryDate"]
        actual = api("supplier_on_time")["suppliers"]
        self.assertEqual({r["supplier"]:(r["received"],r["on_time"]) for r in actual},
                         {s:(n,on_time[s]) for s,n in received.items()})

    def test_native_forecast(self):
        data = api("humidity_risk")
        load = data["integration"]
        self.assertEqual(load["transform"], "Rush.MapForecast")
        self.assertEqual(load["model"], "SC.Data.RushForecast")
        self.assertEqual(load["readings"], 7)
        self.assertEqual(len(data["forecast"]), load["readings"])
        self.assertTrue(load["loaded"].endswith("Z"))
        url = "http://127.0.0.1:52773/api/SC/scmodel/v1/objects/RushForecast"
        with urlopen(authenticated(url), timeout=15) as response:
            model = json.load(response)
        self.assertEqual(model["className"], load["model"])
        self.assertTrue({"uid", "warehouse", "forecastDay", "humidity", "risk"}
                        <= {attr["name"] for attr in model["attributes"]})

    def test_humidity(self):
        data = api("humidity_risk")
        self.assertEqual(data["high_days"][0]["value"],3)
        self.assertEqual([r["high_days"] for r in data["history"]], [8, 5, 1])
        self.assertEqual(data["history"][0]["zone"], "Receiving dock")
        self.assertEqual(data["forecast"][1]["risk"],"Normal")
        expected = sorted((r["location"],r["day"]) for r in data["forecast"] if r["humidity"]>75)
        alerts = api("list_issues")["issues"]
        self.assertEqual(sorted((r["location"],r["description"][:10]) for r in alerts
                                if r["category"]=="Humidity"),expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
