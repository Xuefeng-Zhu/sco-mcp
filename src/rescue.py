"""CrunchCo's one-warehouse, single-level basket BOM. No allocations are saved."""
from collections import Counter, defaultdict
from datetime import timedelta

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


def simulate(orders, stock, shipments, packs):
    """Each shipment is an alternative to the others, evaluated on the same baseline."""
    orders.sort(key=lambda row: (row[1], row[0]))
    demand = sum(parts[PART] for _, _, parts in orders)
    gap = max(0, demand - stock[PART])
    before = allocate(orders, stock, 0)
    after = allocate(orders, stock, packs)
    calls = []
    if gap and before:
        for supplier, name, shipment, due, qty in shipments:
            impact = len(before) - len(allocate(orders, stock, int(qty)))
            if impact > 0:
                calls.append(dict(supplier=supplier, name=name, shipment=shipment,
                                  due=str(due)[:10], packs=int(qty), additional_ready=impact))
    calls.sort(key=lambda c: (-c["additional_ready"], c["due"], c["shipment"]))
    # Keep only the best single shipment per supplier, never add overlapping impacts.
    best = {}
    for call in calls:
        best.setdefault(call["supplier"], call)
    return dict(orders=len(orders), demand=demand, available=stock[PART], gap=gap,
                extra_packs=packs, remaining_gap=max(0, gap-packs),
                baseline_blocked=len(before), blocked=len(after), ready=len(orders)-len(after),
                additional_ready=len(before)-len(after), calls=list(best.values()),
                blocked_orders=list(after.values()),
                unlocked=[row for uid, row in before.items() if uid not in after],
                newly_blocked=[uid for uid in after if uid not in before])


def plan(rows, snapshot, basis, packs):
    # Next Monday strictly after the snapshot. Shipments are counted through snapshot day.
    monday = snapshot + timedelta(days=7-snapshot.weekday())
    tomorrow = (snapshot + timedelta(days=1)).isoformat()+" 00:00:00"
    following = (monday + timedelta(days=1)).isoformat()+" 00:00:00"
    eligible = (monday + timedelta(days=22)).isoformat()+" 00:00:00"
    bom = defaultdict(Counter)
    for product, part, qty in rows("SELECT productId,itemId,quantity FROM SC_Data.BOM WHERE isAlternate=0"):
        bom[product][part] += int(qty)
    # IRIS GROUP BY folds strings to uppercase. Preserve original IDs for line matching.
    shipped = dict(rows("""SELECT MIN(%EXACT(l.salesOrderLineId)),SUM(l.quantityShipped)
        FROM SC_Data.SalesShipmentLine l JOIN SC_Data.SalesShipment s ON s.uid=l.salesShipmentId
        WHERE s.status IN ('Shipped','Delivered') AND s.actualShipDate<?
        GROUP BY l.salesOrderLineId""", tomorrow))
    orders = defaultdict(Counter)
    for uid, promise, request, line, product, qty in rows("""
        SELECT o.uid,o.committedShipDate,o.requestedShipDate,l.uid,l.productId,l.quantity
        FROM SC_Data.SalesOrder o JOIN SC_Data.SalesOrderLine l ON o.uid=l.salesOrderId
        WHERE o.orderStatus IN ('Open','PartialShip') AND (o.committedShipDate<? OR o.requestedShipDate<?)
        """, following, following):
        due = promise if basis == "committed" else request
        remaining = int(qty) - int(shipped.get(line, 0))
        if not due or str(due)[:10] > monday.isoformat() or remaining <= 0:
            continue
        # Components can also be ordered directly.
        for part, count in bom.get(product, {product: 1}).items():
            orders[uid, str(due)[:10]][part] += count * remaining
    stock = Counter({part:int(qty) for part,qty in rows("""
        SELECT productId,SUM(quantity) FROM SC_Data.ProductInventory
        WHERE siteLocationId=? AND quantity>0 AND expirationDate>=? GROUP BY productId""", SITE, eligible)})
    shipments = rows("""SELECT s.supplierId,MIN(%EXACT(p.name)),MIN(%EXACT(s.uid)),s.committedTimeOfArrival,SUM(l.quantityShipped)
        FROM SC_Data.SupplyShipment s JOIN SC_Data.SupplyShipmentLine l ON s.uid=l.supplyShipmentId
        JOIN SC_Data.Supplier p ON p.uid=s.supplierId
        WHERE s.status='Shipped' AND s.deliveredDateTime IS NULL AND s.destinationLocationId=?
        AND s.actualShipDate<? AND s.committedTimeOfArrival<? AND l.productId=?
        GROUP BY s.supplierId,p.name,s.uid,s.committedTimeOfArrival""", SITE,tomorrow,following,PART)
    return dict(basis=basis, ship_by=monday.isoformat(), location=SITE, product=PART,
                **simulate([(uid, due, parts) for (uid, due), parts in orders.items()], stock, shipments, packs))
