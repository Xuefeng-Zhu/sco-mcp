/// One row per supply shipment with its outcome against the committed arrival.
/// Outcome: On time / Late (receipts the RushOnTime KPI counts), Overdue (not delivered,
/// committed before the snapshot day), In transit (not delivered, not yet due),
/// Excluded (delivered but outside the KPI rules: no commitment, after the snapshot,
/// or no purchase order of the same supplier on its lines).
/// DaysLate is fractional days after the commitment (negative = early); for Overdue
/// it counts up to the start of the snapshot day.
Class Rush.BI.SupplyShipments [ ClassType = view, CompileAfter = Rush.BI.Util, DdlAllowed, Not ProcedureBlock, SqlTableName = SupplyShipments, ViewQuery = {
SELECT b.ShipmentId, b.SupplierId, sup.name AS SupplierName, b.PurchaseOrderId,
  b.CarrierId, car.name AS CarrierName, b.ShipmentStatus, b.ShipDate, b.CommittedArrival,
  b.EstimatedArrival, b.ActualArrival,
  CASE WHEN b.ActualArrival IS NULL AND CAST(b.CommittedArrival AS DATE) < Rush_BI.Today() THEN 'Overdue'
       WHEN b.ActualArrival IS NULL THEN 'In transit'
       WHEN b.CommittedArrival IS NULL OR b.PurchaseOrderId IS NULL OR CAST(b.ActualArrival AS DATE) > Rush_BI.Today() THEN 'Excluded'
       WHEN b.ActualArrival > b.CommittedArrival THEN 'Late'
       ELSE 'On time' END AS Outcome,
  CASE WHEN b.ActualArrival IS NULL AND CAST(b.CommittedArrival AS DATE) < Rush_BI.Today()
         THEN ROUND(DATEDIFF('hh', b.CommittedArrival, Rush_BI.Today())/24.0, 1)
       WHEN b.ActualArrival IS NOT NULL AND b.CommittedArrival IS NOT NULL
         THEN ROUND(DATEDIFF('hh', b.CommittedArrival, b.ActualArrival)/24.0, 1) END AS DaysLate,
  Rush_BI.Today() AS SnapshotDate
FROM (SELECT s.uid AS ShipmentId, s.supplierId AS SupplierId, s.carrierId AS CarrierId,
        s.status AS ShipmentStatus, s.actualShipDate AS ShipDate,
        s.committedTimeOfArrival AS CommittedArrival, s.estimatedTimeOfArrival AS EstimatedArrival,
        s.deliveredDateTime AS ActualArrival,
        (SELECT MIN(%EXACT(l.purchaseOrderId)) FROM SC_Data.SupplyShipmentLine l
           JOIN SC_Data.PurchaseOrder p ON p.uid = l.purchaseOrderId
          WHERE l.supplyShipmentId = s.uid AND p.supplierId = s.supplierId) AS PurchaseOrderId
      FROM SC_Data.SupplyShipment s) b
LEFT JOIN SC_Data.Supplier sup ON sup.uid = b.SupplierId
LEFT JOIN SC_Data.Carrier car ON car.uid = b.CarrierId
} ]
{

Parameter READONLY = 1;

}
