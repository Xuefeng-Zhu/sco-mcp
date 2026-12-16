"""Rush_BI views against the pinned CSVs and the REST answers. Needs the running stack."""
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bi"))
sys.path.insert(0, str(ROOT / "tests"))
import export  # noqa: E402
from test_api import api, source  # noqa: E402

TODAY = "2026-12-11"


def as_dicts(view):
    return [dict(zip(view["columns"], r)) for r in view["rows"]]


class TestBI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.TemporaryDirectory()
        data = export.main(cls.out.name)
        cls.v = {k: as_dicts(d) for k, d in data.items()}
        shipments = list(source("supplyShipments"))
        po_supplier = {p["ID"]: p["SupplierId"] for p in source("purchaseOrders")}
        lines = defaultdict(list)
        for line in source("supplyShipmentLines"):
            lines[line["ShipmentId"]].append(line)
        cls.expected = defaultdict(Counter)
        cls.late_lines = 0
        for s in shipments:
            done, due = s["DeliveryDate"], s["CommittedDeliveryDate"]
            owned = any(po_supplier.get(l["OrderId"]) == s["SupplierId"] for l in lines[s["ID"]])
            if done and due and done[:10] <= TODAY and owned:
                cls.expected[s["SupplierId"]]["receipts"] += 1
                if done > due:
                    cls.expected[s["SupplierId"]]["late"] += 1
                    cls.late_lines += len(lines[s["ID"]])
            elif not done and due and due[:10] < TODAY:
                cls.expected[s["SupplierId"]]["overdue"] += 1
                cls.late_lines += len(lines[s["ID"]])
        cls.shipments = shipments

    @classmethod
    def tearDownClass(cls):
        cls.out.cleanup()

    def test_files(self):
        for view in export.VIEWS:
            self.assertTrue((Path(self.out.name) / f"{view}.csv").stat().st_size > 0)
        self.assertGreater((Path(self.out.name) / "sam-monday.xlsx").stat().st_size, 1000)

    def test_supplier_on_time(self):
        rows = {r["SupplierId"]: r for r in self.v["SupplierOnTime"]}
        self.assertEqual(set(rows), set(self.expected))
        for code, e in self.expected.items():
            self.assertEqual(rows[code]["Receipts"], e["receipts"], code)
            self.assertEqual(rows[code]["LateReceipts"], e["late"], code)
            self.assertEqual(rows[code]["OverdueOpen"], e["overdue"], code)
        native = {s["supplier"]: s for s in api("supplier_on_time")["suppliers"]}
        for code, r in rows.items():
            self.assertEqual(r["OnTimeReceipts"], native[code]["on_time"], code)
            self.assertAlmostEqual(float(r["OnTimePct"]), native[code]["percent"], places=1)

    def test_shipments_and_late_lines(self):
        self.assertEqual(len(self.v["SupplyShipments"]), len(self.shipments))
        self.assertEqual(len(self.v["LateShipments"]), self.late_lines)
        for r in self.v["LateShipments"]:
            self.assertIn(r["Outcome"], ("Late", "Overdue"))
            self.assertGreater(float(r["DaysLate"]), 0)

    def test_expiring_lots(self):
        lots = self.v["ExpiringLots"]
        self.assertEqual(len(lots), sum(float(r["Quantity"]) > 0 for r in source("productInventory")))
        cutoff = (date.fromisoformat(TODAY) + timedelta(days=22)).isoformat()
        for r in lots:
            self.assertEqual(r["ShipOK"], int(bool(r["Expiry"]) and r["Expiry"][:10] >= cutoff), r["LotId"])
        products = {r["ProductId"] for r in lots}
        for product in products:
            ok = sorted((r["Expiry"], r["LotId"]) for r in lots
                        if r["ProductId"] == product and r["ShipOK"] and r["SiteId"] == "LOC-WARE-001")
            lot = api("next_lot", product=product, location="LOC-WARE-001")["lot"]
            self.assertEqual(lot and lot["id"], ok[0][1] if ok else None, product)

    def test_humidity(self):
        rows = self.v["HumidityAlerts"]
        self.assertEqual(len(rows), 7)
        open_ids = {i["id"] for i in api("list_issues")["issues"]}
        for r in rows:
            if r["AboveThreshold"]:
                self.assertIn(r["OpenIssueId"], open_ids, r["ForecastDay"])


if __name__ == "__main__":
    unittest.main()
