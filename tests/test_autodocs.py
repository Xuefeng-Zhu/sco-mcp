"""No IRIS needed. Exercise the same generator used inside Rush.AutoDocs."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from autodocs import generate


def warehouse(**flags):
    source = (ROOT / "src/Rush/API.cls").read_text()
    routes = re.search(r"<Routes>.*?</Routes>", source, re.S)[0]
    methods = {}
    for comment, handler in re.findall(r"((?:/// .*\n)+)ClassMethod (\w+)", source):
        methods[handler] = ("", comment.replace("/// ", ""))
    models = json.loads((ROOT / "src/warehouse-schemas.json").read_text())
    return generate(routes, methods, title="CrunchCo Warehouse API", server="/rush/api",
                    prefix="/api", schemas=models, **flags)


class TestAutoDocs(unittest.TestCase):
    def test_dispatch_change(self):
        before = '<Routes><Route Url="/lot/:id" Method="GET" Call="Pick"/></Routes>'
        after = before.replace("</Routes>", '<Route Url="/expiry" Method="GET" Call="Expiry"/></Routes>')
        methods = {"Pick": ("id:%Integer", "Pick a lot"), "Expiry": ("", "Review expiry")}
        old = generate(before, methods, title="New API")
        self.assertEqual(set(old["paths"]), {"/lot/{id}"})
        self.assertEqual(old["paths"]["/lot/{id}"]["get"]["parameters"][0]["schema"]["type"], "integer")
        new = generate(after, {**methods, "Pick": ("id:%String","Scan barcode")}, title="New API")
        self.assertEqual(new["paths"]["/expiry"]["get"]["summary"], "Review expiry")
        pick = new["paths"]["/lot/{id}"]["get"]
        self.assertEqual(pick["summary"], "Scan barcode")
        self.assertEqual(pick["parameters"][0]["schema"]["type"], "string")
        self.assertEqual(set(generate("<Routes/>", {}, title="New API")["paths"]), set())

    def test_warehouse(self):
        for live in (True, False):
            spec = warehouse(public=live, readonly=live)
            routes = spec["paths"]
            self.assertEqual(len(routes), 9 if live else 11)
            self.assertEqual("/close_issue" in routes, not live)
            self.assertEqual("/create_issue" in routes, not live)
            self.assertEqual("security" in spec, not live)
            self.assertNotIn("/mcp", routes)
            self.assertNotIn("/docs", routes)
            for path, item in routes.items():
                op = next(iter(item.values()))
                self.assertEqual(op["operationId"], path[1:])
                self.assertEqual("401" in op["responses"], not live)
                self.assertIn("today", op["responses"]["200"]["content"]["application/json"]["schema"]["required"])
            sim = routes["/simulate_replenishment"]["get"]
            curve, = [p for p in sim["parameters"] if p["name"] == "curve"]
            self.assertEqual(curve["schema"]["enum"], [0,1])
            response = sim["responses"]["200"]["content"]["application/json"]["schema"]
            self.assertIn("curve", response["properties"])
            self.assertNotIn("curve", response["required"])
            params = routes["/next_lot"]["get"]["parameters"]
            self.assertEqual([p["example"] for p in params], ["PART004", "LOC-WARE-001", "2026-12-11"])

    def test_validation(self):
        try:
            from openapi_spec_validator import validate
        except ImportError:
            self.skipTest("Install openapi-spec-validator for complete OpenAPI validation")
        for live in (True, False):
            validate(warehouse(public=live, readonly=live))


if __name__ == "__main__":
    unittest.main(verbosity=2)
