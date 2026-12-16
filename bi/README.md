# Sam's Monday in Tableau

Pick a supplier, see its late and overdue shipments line by line, and decide whom to call. The data comes from five read-only SQL views in the `Rush_BI` schema. They ship in the IPM package with the other Rush classes, so `./setup.sh` installs them.

**Tableau Public report:** [SCO MCP – Sam's Monday Supplier Call List](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOMCPSamsMondaySupplierCallList/Dashboard1). Click a supplier bar to filter the late shipments and call list. The report shows exact committed and actual arrival dates. It sorts shipments by maximum `DaysLate`, largest first, so a delay counts once even when a shipment has several lines.

## Views

Every view reads the live SC_Data tables. `Rush_BI.Today()` returns the snapshot date that setup stored (default 2026-12-11), and `Rush_BI.Threshold()` returns the humidity limit (default 75). Results follow `SNAPSHOT_DATE` and `HUMIDITY_THRESHOLD` after you rerun setup.

| View | One row per | Columns |
|---|---|---|
| `Rush_BI.SupplierOnTime` | supplier | SupplierId, SupplierName, SupplierType, Street, City, State, PostalCode, Receipts, LateReceipts, OnTimeReceipts, OnTimePct, AvgDaysLate, MaxDaysLate, OverdueOpen, InTransit, NextCommittedArrival, SnapshotDate |
| `Rush_BI.LateShipments` | line of a late or overdue supply shipment | SupplierId, SupplierName, Street, City, State, PostalCode, Outcome, ShipmentId, PurchaseOrderId, LineNumber, ProductId, ProductName, Quantity, Unit, ShipDate, CommittedArrival, EstimatedArrival, ActualArrival, DaysLate, CarrierName, SnapshotDate |
| `Rush_BI.SupplyShipments` | supply shipment | ShipmentId, SupplierId, SupplierName, PurchaseOrderId, CarrierId, CarrierName, ShipmentStatus, ShipDate, CommittedArrival, EstimatedArrival, ActualArrival, Outcome, DaysLate, SnapshotDate |
| `Rush_BI.ExpiringLots` | inventory lot with stock | LotId, ProductId, ProductName, Category, SiteId, SiteName, Expiry, DaysToExpiry, Quantity, Unit, Status, ShipOK, SnapshotDate |
| `Rush_BI.HumidityAlerts` | warehouse forecast day | Warehouse, WarehouseName, ForecastDay, Humidity, Risk, Threshold, AboveThreshold, OpenIssueId |

**Outcome** in SupplyShipments uses the same rules as the `RushOnTime` KPI. *On time* and *Late* are receipts delivered by the snapshot date that have a commitment and a purchase order from the same supplier. Late means delivered after the committed arrival. *Overdue* is not delivered and committed before the snapshot day. *In transit* is not delivered and not yet due. *Excluded* is delivered but outside the KPI rules. DaysLate is fractional days after the commitment, negative when early. For Overdue rows it is counted to the start of the snapshot day.

**OnTimePct** equals the dashboard and the `supplier_on_time` tool, for example North Pole Confections 169/304 = 55.6%.

**ShipOK** applies the three-week rule from `next_lot`. A lot may ship only if it expires on or after snapshot day + 22. Status is *Expired*, *Review (expires within 21 days)*, *Ship OK* or *Unknown expiry*.

**Public demo data.** Supplier addresses and purchase-order IDs in the extract come from the [contest dataset](https://github.com/isc-chlangle/sc-developer-contest-setup/tree/90f15b90705043aab2cd79092db925acc3604a62/dataset) © 2026 InterSystems Corporation ([MIT license](data/LICENSE)). The extract contains no phone numbers or email addresses. Use only the contest snapshot for Tableau Public.

Row counts for the pinned snapshot: SupplierOnTime 6, LateShipments 1,082 (lines of 673 late and 22 overdue shipments), SupplyShipments 1,777, ExpiringLots 119, HumidityAlerts 7.

## Export for Tableau Public

Tableau Public cannot reach a local database, so the report runs on an extract. With the stack running:

```sh
bi/export.sh            # or: python3 bi/export.py [output-dir]
```

This writes `bi/data/<View>.csv` and `bi/data/sam-monday.xlsx`, one sheet per view, with real number and date cells. It uses only the Python standard library on the host. Inside the container, [Rush.BI.Util](../src/Rush/BI/Util.cls) `Export()` runs the queries. The committed files in `bi/data/` come from a clean clone at the default settings.

In Tableau Public, select **Create > Web Authoring > Connect to Data > Upload from computer** and pick `sam-monday.xlsx`. You can also use the Tableau Public desktop app with **Microsoft Excel**. Add SupplierOnTime and LateShipments as separate logical tables related on `SupplierId`. Add ExpiringLots and HumidityAlerts as their own data sources or unrelated tables.

## Live connection from Tableau Desktop

1. Publish the IRIS superserver on loopback:

   ```sh
   docker compose -f compose.yaml -f bi/compose.jdbc.yaml up -d sco
   ```

2. Copy the InterSystems JDBC driver (`intersystems-jdbc-*.jar` from [iris-driver-distribution](https://github.com/intersystems-community/iris-driver-distribution)) to Tableau's driver folder, `C:\Program Files\Tableau\Drivers` or `~/Library/Tableau/Drivers`, then restart Tableau.
3. Select **Connect > More… > Other Databases (JDBC)**. Use URL `jdbc:IRIS://127.0.0.1:1972/SC`, dialect *SQL92*, user `superuser`, password `SYS`. You can also use the InterSystems IRIS ODBC driver with **Other Databases (ODBC)**.
4. Choose schema `Rush_BI` and drag in the views.

Port 1972 accepts the demo credentials. Keep it on loopback or behind a private tunnel. `tests/test_bi.py` checks the views against the pinned CSVs and the REST answers.

## Suggested dashboard

1. **Who is late?** A SupplierOnTime bar chart sorted by OnTimePct ascending, colored by LateReceipts. OverdueOpen appears as a label.
2. **What is late?** A LateShipments table showing Outcome, ShipmentId, PurchaseOrderId, ProductName, Quantity, CommittedArrival, ActualArrival, DaysLate and CarrierName, sorted by Outcome (Overdue first) and then DaysLate descending.
3. **Call list.** A supplier text table with SupplierName, address, OverdueOpen, InTransit, NextCommittedArrival, OnTimePct and AvgDaysLate.
4. Selecting a bar in sheet 1 runs a dashboard **filter action** on SupplierId that filters sheets 2 and 3. Clearing the selection shows all suppliers.
5. Optional tabs show ExpiringLots (Status by product, Ship OK vs Review) and HumidityAlerts (humidity line with a threshold reference line).
