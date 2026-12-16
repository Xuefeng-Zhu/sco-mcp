/// One row per warehouse forecast day from the weather service, with the open
/// RushWeather Issue for that day when there is one.
Class Rush.BI.HumidityAlerts [ ClassType = view, CompileAfter = (Rush.BI.Util, SC.Data.RushForecast), DdlAllowed, Not ProcedureBlock, SqlTableName = HumidityAlerts, ViewQuery = {
SELECT f.warehouse AS Warehouse, loc.name AS WarehouseName, f.forecastDay AS ForecastDay,
  f.humidity AS Humidity, f.risk AS Risk,
  Rush_BI.Threshold() AS Threshold,
  CASE WHEN f.Humidity > Rush_BI.Threshold() THEN 1 ELSE 0 END AS AboveThreshold,
  (SELECT MIN(%EXACT(i.uid)) FROM SC_Data.Issue i WHERE i.source = 'RushWeather' AND i.status = 'open'
     AND i.triggerObjectId = f.Warehouse || '/' || f.ForecastDay) AS OpenIssueId
FROM SC_Data.RushForecast f
LEFT JOIN SC_Data.Location loc ON loc.uid = f.Warehouse
} ]
{

Parameter READONLY = 1;

}
