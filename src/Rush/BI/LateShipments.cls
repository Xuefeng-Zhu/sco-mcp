/// One row per shipment line of a Late or Overdue supply shipment: what was late, by how
/// much, and whom to call (supplier and its primary-location address).
Class Rush.BI.LateShipments [ ClassType = view, CompileAfter = Rush.BI.SupplyShipments, DdlAllowed, Not ProcedureBlock, SqlTableName = LateShipments, ViewQuery = {
SELECT s.SupplierId, s.SupplierName, loc.street AS Street, loc.city AS City,
  loc.stateProvince AS State, loc.postalCode AS PostalCode,
  s.Outcome, s.ShipmentId, s.PurchaseOrderId, l.lineNumber AS LineNumber,
  l.productId AS ProductId, p.name AS ProductName, l.quantityShipped AS Quantity,
  l.unitOfMeasure AS Unit, s.ShipDate, s.CommittedArrival, s.EstimatedArrival,
  s.ActualArrival, s.DaysLate, s.CarrierName, s.SnapshotDate
FROM Rush_BI.SupplyShipments s
JOIN SC_Data.SupplyShipmentLine l ON l.supplyShipmentId = s.ShipmentId
LEFT JOIN SC_Data.Product p ON p.uid = l.productId
LEFT JOIN SC_Data.Supplier sup ON sup.uid = s.SupplierId
LEFT JOIN SC_Data.Location loc ON loc.uid = sup.primaryLocationId
WHERE s.Outcome IN ('Late','Overdue')
} ]
{

Parameter READONLY = 1;

}
