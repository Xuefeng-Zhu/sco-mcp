Class Rush.Service Extends %RegisteredObject
{

ClassMethod WritesDisabled() As %Boolean
{
    quit ($system.Util.GetEnviron("RUSH_READ_ONLY")=1)!($system.Util.GetEnviron("RUSH_PUBLIC")=1)
}

/// The native SCO KPI implementation reads expandDimension from the request.
ClassMethod KPI(weather As %Boolean) As %String
{
    new %request
    set %request=##class(%CSP.Request).%New()
    set %request.Data("expandDimension",1)=$select(weather:"warehouse",1:"supplier")
    set name=$select(weather:"RushHumidDays",1:"RushOnTime")
    // SCO 1.7.3 writes a diagnostic dump of %request to the current device.
    set previous=$io
    open "/dev/null":("WNS") use "/dev/null"
    try {
        set result=##class(SC.Core.API.KPI.KpiApiImpl).GetKpiValue(name).%ToJSON()
    } catch ex {
        use previous close "/dev/null" throw ex
    }
    use previous close "/dev/null"
    quit result
}

ClassMethod Query(action As %String, today As %String, threshold As %Integer, product As %String = "", location As %String = "", description As %String = "", live As %Boolean = 0, basis As %String = "committed", packs As %String = "0", strategy As %String = "priority", hold As %String = "", curve As %String = "0") As %String [ Language = python ]
{
    import iris, json, uuid
    from datetime import date, timedelta
    def rows(query,*args):
        return [tuple(row) for row in iris.sql.exec(query,*args)]
    def kpi(weather):
        return json.loads(iris.cls("Rush.Service").KPI(int(weather)))["values"]
    def supplier_rates():
        names = dict(rows("SELECT uid,name FROM SC_Data.Supplier"))
        suppliers = []
        for item in kpi(False):
            d = item["details"]
            count,base = d["rawValue"] or 0,d["baseValue"]
            if base:
                code = item["label"]
                suppliers.append(dict(supplier=code,name=names[code],received=base,on_time=count,
                                      percent=round(100*count/base,1)))
        return sorted(suppliers,key=lambda r:(r["percent"],r["supplier"]))
    def late_orders():
        return rows("""SELECT uid,customerId,committedDeliveryDate,orderStatus FROM SC_Data.SalesOrder
                         WHERE orderStatus<>'Closed' AND committedDeliveryDate<?
                         ORDER BY committedDeliveryDate,uid""",today+" 00:00:00")
    try:
        snapshot = date.fromisoformat(today)
        cutoff = (snapshot+timedelta(days=21)).isoformat()
        eligible = (snapshot+timedelta(days=22)).isoformat()
        if today != snapshot.isoformat():
            raise ValueError()
    except (OverflowError, ValueError):
        return json.dumps({"error":"Use YYYY-MM-DD"})
    def rescue(mode, extra):
        import runpy
        planner = runpy.run_path("/rush/src/rescue.py")
        if strategy not in planner["STRATEGIES"]:
            return {"error":"Use priority, same_day or most_orders"}
        try:
            return planner["plan"](rows, snapshot, mode, extra, strategy, hold,
                                   supplier_rates() if action=="simulate_replenishment" else (), str(curve)=="1")
        except ValueError as exc:
            return {"error":str(exc)}
    result = {"today":today}
    if action == "next_lot":
        if not product.strip():
            return json.dumps({"error":"Product required"})
        q = """SELECT TOP 1 uid,siteLocationId,expirationDate,quantity,quantityUom
               FROM SC_Data.ProductInventory WHERE productId=? AND quantity>0 AND expirationDate>=?"""
        args = [product,eligible+" 00:00:00"]
        if location:
            q += " AND siteLocationId=?"
            args.append(location)
        picks = rows(q+" ORDER BY expirationDate,uid",*args)
        lot = None
        if picks:
            uid,site,expires,qty,uom = picks[0]
            lot = dict(id=uid,location=site,expiry=str(expires)[:10],quantity=float(qty),unit=uom)
        result.update(product=product,excluded_through=cutoff,lot=lot)
    elif action == "simulate_replenishment":
        if basis not in ("committed","requested") or not str(packs).isascii() or not str(packs).isdigit() or len(str(packs))>5:
            return json.dumps({"error":"Use committed or requested and 0 to 99999 whole extra_packs"})
        if str(curve) not in ("0","1"):
            return json.dumps({"error":"Use curve=0 or curve=1"})
        result.update(rescue(basis, int(packs)))
    elif action == "do_this_first":
        actions = []
        monday = rescue("committed", 0)
        if monday.get("calls"):
            first = monday["calls"][0]
            actions.append(f"Call {first['name']} to confirm {first['packs']} packs of {monday['product']} ({first['additional_ready']} orders at stake)")
        # Stock inside the exclusion window needs review, never a shipping recommendation.
        stock = rows("""SELECT TOP 1 productId,expirationDate,quantity FROM SC_Data.ProductInventory
                        WHERE quantity>0 AND expirationDate>=? AND expirationDate<?
                        ORDER BY expirationDate,uid""",today+" 00:00:00",eligible+" 00:00:00")
        if stock:
            code,expiry,qty = stock[0]
            actions.append(f"Review {float(qty):g} {code} units expiring {str(expiry)[:10]}")
        peak = rows("""SELECT TOP 1 Warehouse,ForecastDay,Humidity FROM SC_Data.RushForecast
                       WHERE Humidity>? ORDER BY Humidity DESC,ForecastDay,Warehouse""",threshold)
        if peak:
            site,day,rh = peak[0]
            actions.append(f"Check {site} on {day} ({rh}% RH)")
        if len(actions) < 3:
            overdue = late_orders()
            if overdue:
                uid,customer,due,_ = overdue[0]
                actions.append(f"Follow up with {customer} (due {str(due)[:10]})")
        result["actions"] = actions
    elif action == "supplier_on_time":
        result["suppliers"] = supplier_rates()
    elif action == "expiring_inventory":
        total = expired = soon = 0
        for qty,expiry in rows("SELECT quantity,expirationDate FROM SC_Data.ProductInventory WHERE quantity>0"):
            total += float(qty)
            if expiry and str(expiry)[:10] < today:
                expired += float(qty)
            elif expiry and str(expiry)[:10] <= cutoff:
                soon += float(qty)
        result.update(units=total,expired=expired,expiring=soon,through=cutoff,
                      percent=round(100*soon/total,1) if total else None)
    elif action == "late_sales_orders":
        orders = late_orders()
        from collections import Counter
        counts = Counter(status for _,_,_,status in orders)
        result.update(count=len(orders), fully_shipped=counts["FullShip"], partial=counts["PartialShip"],
                      unshipped=counts["Open"], by_status=dict(counts),
                      oldest=[dict(id=i,customer=c,due=str(d)[:10],status=s) for i,c,d,s in orders[:5]])
    elif action == "revenue_by_product":
        sales = rows("""SELECT l.productId,p.name,SUM(l.value) FROM SC_Data.SalesOrderLine l
                     JOIN SC_Data.SalesOrder o ON o.uid=l.salesOrderId
                     JOIN SC_Data.Product p ON p.uid=l.productId
                     WHERE o.orderStatus='Closed' AND l.valueCurrency='USD'
                     GROUP BY l.productId,p.name ORDER BY 3 DESC,1""")
        result["products"] = [dict(product=i,name=n,usd=round(float(v),2)) for i,n,v in sales]
    elif action == "humidity_risk":
        forecasts = rows("SELECT Warehouse,ForecastDay,Humidity,Risk FROM SC_Data.RushForecast ORDER BY Warehouse,ForecastDay")
        import runpy
        summarize = runpy.run_path("/rush/src/humidity.py")["summarize"]
        history = summarize(snapshot, threshold, {row[0] for row in forecasts})
        from datetime import datetime, timezone
        g = iris.gref("^Rush")
        integration = json.loads(g["integration"])
        fetched = g["weatherFetched"]
        integration["source"] = "Open-Meteo" if fetched else "simulated"
        credit = dict(attribution="https://open-meteo.com/", license="https://creativecommons.org/licenses/by/4.0/")
        if fetched:
            age = datetime.now(timezone.utc) - datetime.fromisoformat(fetched.replace("Z","+00:00"))
            integration.update(fetched=fetched, stale=age > timedelta(minutes=32),
                               **credit)
        if live:
            data = json.loads(iris.cls("Rush.Weather").Live())
            extra = dict(status=data["status"], source="Open-Meteo", **credit)
            if data["status"] == "ok":
                extra.update(fetched=data["fetched"], timezone="America/New_York",
                             high_days=sum(rh > threshold for _,_,rh in data["rows"]),
                             forecast=[dict(location=s,day=d,humidity=rh,
                                            risk="High" if rh > threshold else "Normal")
                                       for s,d,rh in data["rows"]])
            result["live"] = extra
        result.update(threshold=threshold,high_days=kpi(True),history=history,
                      integration=integration,
                      forecast=[dict(location=s,day=d,humidity=h,risk=r) for s,d,h,r in forecasts])
    elif action == "list_issues":
        issues = rows("""SELECT uid,impactedObjectId,issueCategory,description,source FROM SC_Data.Issue
                         WHERE status='open' ORDER BY ID DESC""")
        local = not iris.cls("Rush.Service").WritesDisabled()
        result["local"] = local
        result["issues"] = [dict(id=i,location=s,category=c,description=d,
                                 can_close=bool(local and c=="Humidity" and source=="RushWeather"))
                            for i,s,c,d,source in issues]
    elif action == "create_issue":
        if not 1 <= len(description.strip()) <= 128 or not rows("SELECT uid FROM SC_Data.Location WHERE uid=?",location):
            return json.dumps({"error":"Known location and 1-128 character description required"})
        uid = str(uuid.uuid4())
        iris.sql.exec("""INSERT INTO SC_Data.Issue (uid,impactedObjectType,impactedObjectId,issueCategory,
                       description,status,severity,urgency,source,triggerType)
                       VALUES (?,'Location',?,'Operations',?,'open',3,3,'Rush','API')""",uid,location,description)
        result.update(id=uid,status="open")
    else:
        return json.dumps({"error":"Unknown operation"})
    return json.dumps(result)
}
}
