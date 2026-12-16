"""Cross-check the live SCO plan against independent CSV allocation, including order IDs."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError

from test_api import api, source

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rescue import simulate


class Rescue(unittest.TestCase):
    def test_alternatives_are_independent_and_tie_breaks_are_stable(self):
        orders = [("Z", "2026-12-14", Counter(PART001=3)),
                  ("A", "2026-12-14", Counter(PART001=2)),
                  ("B", "2026-12-13", Counter(PART001=1, OTHER=1))]
        inbound = [("S1","A","3","2026-12-12",3), ("S1","A","2","2026-12-13",5),
                   ("S2","B","1","2026-12-13",5), ("S3","C","4","2026-12-10",2)]
        stock = Counter(PART001=0)
        plan = simulate(orders, stock, inbound, 3)
        self.assertEqual([r["id"] for r in plan["unlocked"]], ["A"])
        self.assertEqual([r["id"] for r in plan["blocked_orders"]], ["B","Z"])
        self.assertEqual([(c["shipment"], c["additional_ready"]) for c in plan["calls"]],
                         [("1",2),("2",2),("4",1)])
        self.assertEqual(stock["PART001"], 0)
        self.assertFalse(simulate([], stock, inbound, 5)["calls"])

    def test_pinned_orders(self):
        monday = date(2026,12,14)
        stock = Counter()
        for row in source("productInventory"):
            if (row["LocationId"] == "LOC-WARE-001" and float(row["Quantity"])>0
                    and date.fromisoformat(row["ExpirationDate"][:10]) > monday + timedelta(days=21)):
                stock[row["ProductId"]] += int(float(row["Quantity"]))
        shipped = Counter()
        for row in source("salesShipmentLines"):
            shipped[row["OrderLineId"]] += int(row["Quantity"])
        parts = defaultdict(list)
        for row in source("BOM"):
            parts[row["ProductId"]].append((row["ItemId"],int(row["Quantity"])))
        demands = defaultdict(Counter)
        for line in source("salesOrderLines"):
            units = int(line["Quantity"]) - shipped[line["ID"]]
            if units > 0:
                for part,n in parts[line["ProductId"]]:
                    demands[line["OrderId"]][part] += units*n
        for basis,field,total,gap,blocked in [
            ("committed","CommittedShipDate",140,50,[23,13,0,0]),
            ("requested","RequestShipDate",149,63,[29,18,6,0]),
        ]:
            due = sorted((o[field],o["ID"]) for o in source("salesOrders")
                         if o["Status"] in ("Open","PartialShip") and o[field]<=monday.isoformat()
                         and o["ID"] in demands)
            for extra, expected in zip([0,20,50,63],blocked):
                with self.subTest(basis=basis, extra=extra):
                    available = stock.copy()
                    available["PART001"] += extra
                    wait = []
                    for _,uid in due:
                        if all(available[p]>=qty for p,qty in demands[uid].items()):
                            available.subtract(demands[uid])
                        else:
                            wait.append(uid)
                    result = api("simulate_replenishment",basis=basis,extra_packs=extra)
                    self.assertEqual([x["id"] for x in result["blocked_orders"]], wait)
                    self.assertEqual(result["orders"], total)
                    self.assertEqual(result["gap"], gap)
                    self.assertEqual(result["blocked"], expected)
                    self.assertEqual(result["ready"], total-expected)
                    self.assertEqual(result["additional_ready"], blocked[0]-expected)
                    self.assertEqual(result["available"], 70)
                    self.assertEqual(result["ship_by"], "2026-12-14")
                    call = result["calls"][0]
                    self.assertEqual((call["name"],call["packs"],call["additional_ready"]),
                                     ("Cocoa Ridge Chocolatiers",440,blocked[0]))
                    if extra == 0:
                        base = set(wait)
                    self.assertEqual({o["id"] for o in result["unlocked"]},base-set(wait))
                    self.assertEqual(set(result["newly_blocked"]),set(wait)-base)

    def test_invalid_plan(self):
        for query in [{"basis":"bad"},{"basis":""}]+[{"extra_packs":v} for v in ("", "-1","1.5","100000","NaN")]:
            with self.subTest(query=query), self.assertRaises(HTTPError) as exc:
                api("simulate_replenishment", **query)
            self.assertEqual(exc.exception.code,400)

    def test_fulfillment(self):
        data = api("late_sales_orders")
        self.assertEqual((data["count"],data["fully_shipped"],data["partial"],data["unshipped"]),
                         (89,78,9,2))
        self.assertEqual(sum(data["by_status"].values()),data["count"])
