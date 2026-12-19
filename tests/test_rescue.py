"""Cross-check the live SCO plan against independent CSV allocation, including order IDs."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError

from test_api import api, source

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rescue import simulate, strategy_curve, STRATEGIES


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

    def test_curve_keeps_non_monotone_steps_and_customer_ids(self):
        # With three packs the earlier, larger order displaces both small ones.
        orders = [(uid, "2026-12-14", Counter(PART001=n))
                  for uid, n in [("B", 1), ("A", 3), ("C", 1)]]
        stock = Counter()
        curve = strategy_curve(orders, stock, {"A":"north", "B":"east", "C":"west"})
        points = curve["points"]
        self.assertEqual([r["packs"] for r in points], list(range(51)))
        self.assertEqual([r["priority"] for r in points[:4]], [0,1,2,1])
        self.assertEqual(points[3]["drops"], {"priority":["B","C"]})
        self.assertEqual(curve["orders"]["B"]["customer"], "east")
        for point in points:
            comparison = simulate(orders.copy(), stock, [], point["packs"])["comparison"]
            self.assertEqual([point[k] for k in STRATEGIES], [p["ready"] for p in comparison])
        self.assertFalse(stock)
        self.assertEqual(orders[0][0], "B")

    def test_curve_honors_non_candy_constraints(self):
        orders = [("A","2026-12-14",Counter(PART001=1, PART004=1))]
        held = strategy_curve(orders, Counter(), {"A":"north"})
        self.assertTrue(all(p[k] == 0 for p in held["points"] for k in STRATEGIES))
        self.assertFalse(strategy_curve([],Counter(),{})["orders"])

    def test_live_curve(self):
        self.assertNotIn("curve", api("simulate_replenishment"))
        curve = api("simulate_replenishment", curve=1)["curve"]
        points = curve["points"]
        self.assertEqual([next(p["packs"] for p in points if p[k]>=135) for k in STRATEGIES],
                         [35,35,33])
        self.assertEqual({curve["orders"][uid]["customer"] for uid in points[6]["drops"]["priority"]},
                         {"CUST005","CUST008"})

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

    def test_decision_scenarios(self):
        for strategy,ready in zip(("priority","same_day","most_orders"), (119,121,122)):
            plan = api("simulate_replenishment", extra_packs=6, strategy=strategy)
            self.assertEqual(plan["ready"],ready)
            self.assertEqual([r["ready"] for r in plan["comparison"]],[119,121,122])
            if strategy != "priority":
                self.assertFalse(plan["newly_blocked"])
        trial = api("simulate_replenishment", extra_packs=20, strategy="most_orders")
        delta = trial["comparison"][2]
        self.assertEqual((trial["ready"],len(delta["gained"]),len(delta["displaced"])),(129,4,2))
        self.assertEqual(trial["outlook"][-1]["shortages"], {"PART001":69,"PART004":15})

    def test_inspection_hold(self):
        base = api("simulate_replenishment", extra_packs=50)
        for lot in base["eligible_lots"]:
            result = api("simulate_replenishment", extra_packs=50, hold_lot=lot["id"])
            self.assertEqual(result["ready_without_hold"],140)
            self.assertEqual(result["gingerbread_available"],140-lot["packs"])
            self.assertEqual(len(result["lost_to_hold"]),result["blocked"])
            if lot["packs"]==50:
                self.assertEqual(result["ready"],133)
        self.assertEqual(api("simulate_replenishment", extra_packs=50),base)
        for params in [{"strategy":"bad"},{"hold_lot":"missing"},{"hold_lot":" "},{"strategy":""}]:
            with self.assertRaises(HTTPError) as exc:
                api("simulate_replenishment",**params)
            self.assertEqual(exc.exception.code,400)

    def test_distance_and_slip(self):
        from rescue import distance
        for coordinate in [None, "400,1", "0,190", "bad", "nan,2"]:
            self.assertIsNone(distance(coordinate,"0,0"))
        trial = api("simulate_replenishment")
        c = trial["calls"][0]
        self.assertEqual((c["overdue_days"], c["distance_km"], c["on_time_pct"]),(2,55.5,67))
        self.assertEqual([d["order_days"] for d in trial["delay_impact"]],[23,51,83])
        self.assertEqual(trial["outlook"][-1]["shortages"], {"PART001":89,"PART004":15})

    def test_joint_maximum_by_exhaustive_search(self):
        from itertools import combinations
        # One small candy request would consume all available gingerbread.
        needs = [Counter(PART001=a,PART004=b) for a,b in [(1,4),(2,1),(2,1),(3,1),(4,0)]]
        orders = [(str(i),"2026-12-14",row) for i,row in enumerate(needs)]
        for candy in range(1,13):
            for cookies in range(6):
                stock = Counter(PART004=cookies)
                capacity = stock + Counter(PART001=candy)
                maximum = max(n for n in range(len(needs)+1) for group in combinations(needs,n)
                              if not (sum(group,Counter())-capacity))
                self.assertEqual(simulate(orders,stock,[],candy,"most_orders")["ready"],maximum)
