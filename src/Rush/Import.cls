Class Rush.Import Extends %RegisteredObject
{

/// Positional mappings for the pinned CSV revision. SCO ID is generated, uid is the external key.
ClassMethod Load() [ Language = python ]
{
    import csv, iris
    tables = {
        "Location": "uid name type status street city stateProvince country postalCode coordinates",
        "Product": "uid name type productBrand productCategory productFamily -",
        "Supplier": "uid name type status primaryLocationId",
        "Customer": "uid name type status primaryLocationId",
        "Carrier": "uid name type status",
        "BOM": "uid productId itemId parentItemId quantity unitOfMeasure isAlternate substituteFor",
        "DemandPlan": "uid productId locationId startDate timeFrameDays quantity quantityUom",
        "InventoryThreshold": "uid siteLocationId productId quantityUpperThreshold quantityLowerThreshold",
        "ProductInventory": "uid siteLocationId productId quantity quantityUom expirationDate",
        "PurchaseOrder": "uid supplierId orderStatus orderPlacedDate shipToLocationId orderValue orderCurrency requestedShipDate requestedDeliveryDate",
        "SalesOrder": "uid customerId orderStatus - orderPlacedDate shipToLocationId orderValue orderCurrency requestedShipDate requestedDeliveryDate committedShipDate committedDeliveryDate"
    }
    for side, order, party in [("Sales","salesOrder","customer"), ("Supply","purchaseOrder","supplier")]:
        tables[order[0].upper()+order[1:]+"Line"] = f"uid {order}Id lineNumber productId quantity unitOfMeasure status value valueCurrency"
        tables[side+"Shipment"] = f"uid {party}Id status carrierId originLocationId destinationLocationId actualShipDate estimatedTimeOfArrival deliveredDateTime requestedTimeOfArrival committedTimeOfArrival transportMode latestCoordinate"
        tables[side+"ShipmentLine"] = f"uid {side.lower()}ShipmentId lineNumber {order}LineId {order}Id {order}LineNumber productId quantityShipped unitOfMeasure"

    iris.tstart()
    try:
        for table, fields in tables.items():
            file = table[0].lower()+table[1:]+"s"
            file = {"BOM":"BOM","DemandPlan":"demandPlan","ProductInventory":"productInventory"}.get(table,file)
            columns = fields.split()
            names = [c for c in columns if c != "-"]
            placeholders = ",".join("NULLIF(?,'missing')" for c in names)
            sql = iris.sql.prepare(f"INSERT INTO SC_Data.{table} ({','.join(names)}) VALUES ({placeholders})")
            with open("/dataset/"+file+".csv", newline="") as stream:
                rows = csv.reader(stream)
                next(rows)
                for n, row in enumerate(rows,1):
                    values = [int(v=="YES") if c=="isAlternate" else v or 'missing'
                              for c,v in zip(columns,row,strict=True) if c!="-"]
                    try:
                        sql.execute(*values)
                    except Exception:
                        print(n,values,flush=True)
                        raise
                print(table,n,flush=True)
        iris.sql.exec("UPDATE SC_Data.SupplyShipment SET actualTimeOfArrival=deliveredDateTime")
        iris.sql.exec("UPDATE SC_Data.SalesShipment SET actualTimeOfArrival=deliveredDateTime")
        iris.sql.exec("UPDATE SC_Data.ProductInventory SET lotNumber=uid")
        iris.tcommit()
    except Exception:
        iris.trollback()
        raise
}
}
