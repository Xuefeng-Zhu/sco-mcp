Class Rush.Analytics Extends %RegisteredObject
{
ClassMethod Eligible(shipment, supplier, arrival, promise) As %String
{
    if (arrival="")!(promise="")!($extract(arrival,1,10)]^Rush("today")) quit "No"
    &sql(SELECT TOP 1 p.ID INTO :po FROM SC_Data.SupplyShipmentLine l
         JOIN SC_Data.PurchaseOrder p ON l.purchaseOrderId=p.uid
         WHERE l.supplyShipmentId=:shipment AND p.supplierId=:supplier)
    quit $select(SQLCODE=0:"Yes",1:"No")
}

ClassMethod Register(weather As %Boolean) As %Status
{
    set name=$select(weather:"RushHumidDays",1:"RushOnTime")
    &sql(SELECT ID INTO :id FROM SC_Core_Analytics_KPI.KpiDefinition WHERE name=:name)
    if SQLCODE=0 quit 1
    set k=##class(SC.Core.Analytics.KPI.KpiDefinition).%New()
    set k.name=name,k.type="DeepSee",k.status="Active",k.issueKpi=0
    set k.label=$select(weather:"Humid forecast days",1:"Supplier on-time delivery (%)")
    if 'weather set k.baseObject="SupplyShipment"
    set spec=##class(SC.Core.Analytics.KPI.DeepseeKpiSpec).%New()
    set spec.namespace="SC",spec.kpiMeasure="%COUNT"
    set spec.cube=$select(weather:"RushWeather",1:"RushDelivery")
    set spec.valueType=$select(weather:"raw",1:"percentage")
    if 'weather do spec.baseConditions.Insert("[Receipt].[H1].[Eligible].&[Yes]")
    do spec.kpiConditions.Insert($select(weather:"[Alert].[H1].[Risk].&[High]",1:"[Timing].[H1].[Result].&[OnTime]"))
    set dim=##class(SC.Core.Analytics.KPI.KpiDimension).%New()
    set dim.name=$select(weather:"warehouse",1:"supplier"),dim.label=dim.name
    set dim.cubeDimension=$select(weather:"[Warehouse].[H1].[Code]",1:"[Supplier].[H1].[Code]")
    do spec.kpiDimensions.Insert(dim)
    set k.deepseeKpiSpec=spec
    quit k.%Save()
}
}
