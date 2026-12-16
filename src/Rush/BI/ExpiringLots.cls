/// One row per inventory lot with stock. ShipOK follows the three-week rule used by
/// next_lot: a lot may ship only if it expires on or after snapshot day + 22, so every
/// lot expiring on day 21 or earlier is flagged for review instead.
Class Rush.BI.ExpiringLots [ ClassType = view, CompileAfter = Rush.BI.Util, DdlAllowed, Not ProcedureBlock, SqlTableName = ExpiringLots, ViewQuery = {
SELECT i.uid AS LotId, i.productId AS ProductId, p.name AS ProductName,
  p.productCategory AS Category, i.siteLocationId AS SiteId, loc.name AS SiteName,
  i.expirationDate AS Expiry, DATEDIFF('dd', Rush_BI.Today(), i.expirationDate) AS DaysToExpiry,
  i.quantity AS Quantity, i.quantityUom AS Unit,
  CASE WHEN i.expirationDate IS NULL THEN 'Unknown expiry'
       WHEN CAST(i.expirationDate AS DATE) < Rush_BI.Today() THEN 'Expired'
       WHEN i.expirationDate < DATEADD('dd', 22, Rush_BI.Today()) THEN 'Review (expires within 21 days)'
       ELSE 'Ship OK' END AS Status,
  CASE WHEN i.expirationDate >= DATEADD('dd', 22, Rush_BI.Today()) THEN 1 ELSE 0 END AS ShipOK,
  Rush_BI.Today() AS SnapshotDate
FROM SC_Data.ProductInventory i
LEFT JOIN SC_Data.Product p ON p.uid = i.productId
LEFT JOIN SC_Data.Location loc ON loc.uid = i.siteLocationId
WHERE i.quantity > 0
} ]
{

Parameter READONLY = 1;

}
