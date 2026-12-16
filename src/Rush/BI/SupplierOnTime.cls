/// One row per supplier. Receipts, LateReceipts and OnTimePct use the RushOnTime KPI rules
/// (On time + Late outcomes), so OnTimePct matches the dashboard and MCP tool.
/// OverdueOpen and InTransit are shipments not yet delivered; NextCommittedArrival is the
/// earliest commitment among them. The address is the supplier's primary location, the
/// only contact data in the snapshot.
Class Rush.BI.SupplierOnTime [ ClassType = view, CompileAfter = Rush.BI.SupplyShipments, DdlAllowed, Not ProcedureBlock, SqlTableName = SupplierOnTime, ViewQuery = {
SELECT sup.uid AS SupplierId, sup.name AS SupplierName, sup.type AS SupplierType,
  loc.street AS Street, loc.city AS City, loc.stateProvince AS State, loc.postalCode AS PostalCode,
  a.Receipts, a.LateReceipts, a.Receipts - a.LateReceipts AS OnTimeReceipts,
  ROUND(100.0*(a.Receipts - a.LateReceipts)/a.Receipts, 1) AS OnTimePct,
  a.AvgDaysLate, a.MaxDaysLate, a.OverdueOpen, a.InTransit, a.NextCommittedArrival,
  Rush_BI.Today() AS SnapshotDate
FROM SC_Data.Supplier sup
JOIN (SELECT SupplierId,
        SUM(CASE WHEN Outcome IN ('On time','Late') THEN 1 ELSE 0 END) AS Receipts,
        SUM(CASE WHEN Outcome = 'Late' THEN 1 ELSE 0 END) AS LateReceipts,
        ROUND(AVG(CASE WHEN Outcome = 'Late' THEN DaysLate END), 1) AS AvgDaysLate,
        MAX(CASE WHEN Outcome = 'Late' THEN DaysLate END) AS MaxDaysLate,
        SUM(CASE WHEN Outcome = 'Overdue' THEN 1 ELSE 0 END) AS OverdueOpen,
        SUM(CASE WHEN Outcome = 'In transit' THEN 1 ELSE 0 END) AS InTransit,
        MIN(CASE WHEN Outcome IN ('Overdue','In transit') THEN CommittedArrival END) AS NextCommittedArrival
      FROM Rush_BI.SupplyShipments GROUP BY SupplierId) a ON a.SupplierId = sup.uid
LEFT JOIN SC_Data.Location loc ON loc.uid = sup.primaryLocationId
WHERE a.Receipts > 0
} ]
{

Parameter READONLY = 1;

}
