"""CrunchCo's one-warehouse, single-level basket BOM. No allocations are saved."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from math import asin, cos, radians, sin, sqrt

SITE = "LOC-WARE-001"
PART = "PART001"


def allocate(orders, stock, packs):
    available = stock.copy()
    available[PART] += packs
    blocked = {}
    for uid, due, needed in orders:
        missing = needed - available
        if missing:
            blocked[uid] = dict(id=uid, ship_by=due, packs=needed[PART], missing=dict(missing))
        else:
            available.subtract(needed)
    return blocked


COOKIE = "PART004"
STRATEGIES = ("priority", "same_day", "most_orders")


def distance(start, end):
    """Straight-line distance from the carrier's last reported position, never an ETA."""
    try:
        a,b = map(float,start.split(","))
        c,d = map(float,end.split(","))
        if not (abs(a)<=90 and abs(c)<=90 and abs(b)<=180 and abs(d)<=180):
            return None
        x = sin(radians(c-a)/2)**2 + cos(radians(a))*cos(radians(c))*sin(radians(d-b)/2)**2
        return round(12742 * asin(sqrt(min(1,x))), 1)
    except (AttributeError, TypeError, ValueError):
        return None


def reserved_queue(orders, before, strategy):
    if strategy == "priority":
        return orders
    kept = [o for o in orders if o[0] not in before]
    rest = [o for o in orders if o[0] in before]
    if strategy == "same_day":
        rest.sort(key=lambda o: (o[1], o[2][PART], o[0]))
    else:
        rest.sort(key=lambda o: (o[2][PART], o[1], o[0]))
    return kept + rest


def maximum_queue(queue, stock, packs, reserved):
    """Keep stock-only promises, then maximize count across constrained ingredients.

    Candy-only cases are already sorted by demand. With another
    shortage keep the best subset at each vector of costs, breaking ties by queue order.
    """
    left = stock.copy()
    left[PART] += packs
    for _,_,parts in queue[:reserved]:
        left.subtract(parts)
    rest = queue[reserved:]
    demand = Counter()
    for _,_,parts in rest:
        demand.update(parts)
    scarce = set(demand-left)
    if scarce <= {PART}:
        return queue
    parts = sorted(scarce)
    capacity = tuple(left[p] for p in parts)
    states = {(0,) * len(parts): ()}
    for index, (_, _, needed) in enumerate(rest):
        cost = tuple(needed[p] for p in parts)
        for used, chosen in list(states.items()):
            key = tuple(a + b for a, b in zip(used, cost))
            if any(x > limit for x, limit in zip(key, capacity)):
                continue
            candidate = chosen+(index,)
            old = states.get(key)
            if old is None or (-len(candidate),candidate)<(-len(old),old):
                states[key] = candidate
    best = set(min(states.values(), key=lambda v:(-len(v),v)))
    ids = {rest[i][0] for i in best}
    return queue[:reserved] + sorted(rest,key=lambda o: o[0] not in ids)


def scenario(orders, stock, packs, before, strategy):
    queue = reserved_queue(orders, before, strategy)
    if strategy == "most_orders":
        queue = maximum_queue(queue, stock, packs, len(orders) - len(before))
    return allocate(queue, stock, packs)


def simulate(orders, stock, shipments, packs, strategy="priority"):
    """Each shipment is an independent alternative to receiving no packs."""
    orders.sort(key=lambda row: (row[1], row[0]))
    demand = sum(parts[PART] for _, _, parts in orders)
    gap = max(0, demand - stock[PART])
    before = allocate(orders, stock, 0)
    cases = {rule: scenario(orders, stock, packs, before, rule) for rule in STRATEGIES}
    after = cases[strategy]
    priority = cases["priority"]
    comparison = [dict(strategy=rule, ready=len(orders)-len(blocked),
                  gained=sorted(priority.keys()-blocked.keys()), displaced=sorted(blocked.keys()-priority.keys()))
                  for rule,blocked in cases.items()]
    calls = []
    if gap and before:
        for supplier, name, shipment, due, qty in shipments:
            impact = len(before) - len(scenario(orders, stock, int(qty), before, strategy))
            if impact > 0:
                calls.append(dict(supplier=supplier, name=name, shipment=shipment,
                                  due=str(due)[:10], packs=int(qty), additional_ready=impact))
    calls.sort(key=lambda c: (-c["additional_ready"], c["due"], c["shipment"]))
    # Keep only the best single shipment per supplier, never add overlapping impacts.
    best = {}
    for call in calls:
        best.setdefault(call["supplier"], call)
    return dict(strategy=strategy, comparison=comparison, orders=len(orders), demand=demand, available=stock[PART], gap=gap,
                extra_packs=packs, remaining_gap=max(0, gap-packs),
                baseline_blocked=len(before), blocked=len(after), ready=len(orders)-len(after),
                additional_ready=len(before)-len(after), calls=list(best.values()),
                blocked_orders=list(after.values()),
                unlocked=[row for uid, row in before.items() if uid not in after],
                newly_blocked=[uid for uid in after if uid not in before])


def strategy_curve(orders, stock, customers):
    """One inventory snapshot, no writes. Counts can decrease as queues reshuffle."""
    due = sorted(orders, key=lambda o: (o[1], o[0]))
    before = allocate(due, stock, 0)
    points = []
    affected = set()
    previous = {}
    for packs in range(51):
        point = {"packs": packs, "drops": {}}
        for rule in STRATEGIES:
            blocked = set(scenario(due, stock, packs, before, rule))
            point[rule] = len(due) - len(blocked)
            affected.update(blocked)
            if packs and len(blocked) > len(previous[rule]):
                point["drops"][rule] = sorted(blocked - previous[rule])
            previous[rule] = blocked
        points.append(point)
    return dict(points=points, orders={
        uid: dict(customer=customers[uid], ship_by=day)
        for uid, day, _ in due if uid in affected
    })


def plan(rows, snapshot, basis, packs, strategy="priority", hold="", rates=(), curve=False):
    # Next Monday strictly after the snapshot. Shipments are counted through snapshot day.
    monday = snapshot + timedelta(days=7-snapshot.weekday())
    tomorrow = (snapshot + timedelta(days=1)).isoformat()+" 00:00:00"
    following = (monday + timedelta(days=1)).isoformat()+" 00:00:00"
    horizon = (monday + timedelta(days=4)).isoformat()+" 00:00:00"
    bom = defaultdict(Counter)
    for product, part, qty in rows("SELECT productId,itemId,quantity FROM SC_Data.BOM WHERE isAlternate=0"):
        bom[product][part] += int(qty)
    # IRIS GROUP BY folds strings to uppercase. Preserve original IDs for line matching.
    shipped = dict(rows("""SELECT MIN(%EXACT(l.salesOrderLineId)),SUM(l.quantityShipped)
        FROM SC_Data.SalesShipmentLine l JOIN SC_Data.SalesShipment s ON s.uid=l.salesShipmentId
        WHERE s.status IN ('Shipped','Delivered') AND s.actualShipDate<?
        GROUP BY l.salesOrderLineId""", tomorrow))
    orders = defaultdict(Counter)
    customers = {}
    for uid, promise, request, line, product, qty, customer in rows("""
        SELECT o.uid,o.committedShipDate,o.requestedShipDate,l.uid,l.productId,l.quantity,o.customerId
        FROM SC_Data.SalesOrder o JOIN SC_Data.SalesOrderLine l ON o.uid=l.salesOrderId
        WHERE o.orderStatus IN ('Open','PartialShip') AND (o.committedShipDate<? OR o.requestedShipDate<?)
        """, horizon, horizon):
        due = promise if basis == "committed" else request
        remaining = int(qty) - int(shipped.get(line, 0))
        if not due or str(due)[:10] >= horizon[:10] or remaining <= 0:
            continue
        customers[uid] = customer
        # Components can also be ordered directly.
        for part, count in bom.get(product, {product: 1}).items():
            orders[uid, str(due)[:10]][part] += count * remaining
    lots = [(uid,part,int(qty),str(expiry)[:10]) for uid,part,qty,expiry in rows("""
        SELECT uid,productId,quantity,expirationDate FROM SC_Data.ProductInventory
        WHERE siteLocationId=? AND quantity>0 AND expirationDate IS NOT NULL
        ORDER BY expirationDate,uid""", SITE)]
    options = [dict(id=uid, packs=qty, expiry=expiry) for uid,part,qty,expiry in lots
               if part==COOKIE and expiry>(monday+timedelta(days=21)).isoformat()]
    if hold and hold not in {item["id"] for item in options}:
        return {"error":"Choose an eligible Monday PART004 lot at LOC-WARE-001"}
    def supply(day, excluded):
        stock = Counter()
        cutoff = (day+timedelta(days=21)).isoformat()
        for uid,part,qty,expiry in lots:
            if uid!=excluded and expiry>cutoff:
                stock[part]+=qty
        return stock
    def through(day):
        return sorted([(uid,due,parts) for (uid,due),parts in orders.items() if due<=day.isoformat()],
                      key=lambda row:(row[1],row[0]))
    shipments = rows("""SELECT s.supplierId,MIN(%EXACT(p.name)),MIN(%EXACT(s.uid)),s.committedTimeOfArrival,
        SUM(l.quantityShipped),MIN(%EXACT(s.latestCoordinate))
        FROM SC_Data.SupplyShipment s JOIN SC_Data.SupplyShipmentLine l ON s.uid=l.supplyShipmentId
        JOIN SC_Data.Supplier p ON p.uid=s.supplierId
        WHERE s.status='Shipped' AND s.deliveredDateTime IS NULL AND s.destinationLocationId=?
        AND s.actualShipDate<? AND s.committedTimeOfArrival<? AND l.productId=?
        GROUP BY s.supplierId,p.name,s.uid,s.committedTimeOfArrival""", SITE,tomorrow,following,PART)
    positions = {row[2]:row[5] for row in shipments}
    location = rows("SELECT coordinates FROM SC_Data.Location WHERE uid=?", SITE)
    history = {s["supplier"]:s["percent"] for s in rates}
    due = through(monday)
    stock = supply(monday,hold)
    result = simulate(due,stock,[r[:5] for r in shipments],packs,strategy)
    if curve:
        result["curve"] = strategy_curve(due, stock, customers)
    for call in result["calls"]:
        call.update(last_position=positions[call["shipment"]] or None,
                    distance_km=distance(positions[call["shipment"]],location[0][0] if location else None),
                    on_time_pct=history.get(call["supplier"]),
                    overdue_days=max(0,(snapshot-date.fromisoformat(call["due"])).days))
    # Compare a quarantine with exactly the same replenishment and policy.
    no_hold = simulate(due,supply(monday,""),[],packs,strategy) if hold else result
    blocked = {o["id"] for o in result["blocked_orders"]}
    original = {o["id"] for o in no_hold["blocked_orders"]}
    days, delays = [], []
    first = result["calls"][0] if result["calls"] else None
    order_days = 0
    for delay in range(4):
        day = monday+timedelta(days=delay)
        pool = through(day)
        inventory = supply(day,hold)
        total = Counter()
        for _,_,parts in pool:
            total.update(parts)
        shortage = total-inventory
        if delay<3 and first:
            before = allocate(pool,inventory,0)
            on_time = scenario(pool, inventory, first["packs"], before, strategy)
            impacted = len(before) - len(on_time)
            order_days += impacted
            delays.append(dict(days=delay+1,through=day.isoformat(),orders_at_risk=impacted,order_days=order_days))
        inventory[PART] += packs
        # Independent cumulative snapshots. No receipt other than the selected packs.
        days.append(dict(day=day.isoformat(),orders=len(pool),stock_only=dict(shortage),
                         shortages=dict(total-inventory)))
    return dict(basis=basis, ship_by=monday.isoformat(), location=SITE, product=PART,
                hold_lot=hold, eligible_lots=options, ready_without_hold=no_hold["ready"],
                lost_to_hold=sorted(blocked-original), gained_after_hold=sorted(original-blocked),
                gingerbread_available=stock[COOKIE], outlook=days,
                delay_impact=delays, **result)
