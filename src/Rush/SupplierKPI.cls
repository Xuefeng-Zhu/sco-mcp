/// Present RushOnTime by supplier in the same order as Sam's call list.
Class Rush.SupplierKPI Extends %DeepSee.KPI
{
XData KPI [ XMLNamespace = "http://www.intersystems.com/deepsee/kpi" ]
{
<kpi name="Rush/Suppliers" sourceType="manual">
  <property name="Received"/>
  <property name="OnTime"/>
  <property name="Late"/>
  <property name="Rate"/>
</kpi>
}

Method %OnExecute() As %Status
{
    set data={}.%FromJSON(##class(Rush.Service).Query("supplier_on_time",^Rush("today"),^Rush("limit")))
    set ..%seriesCount=data.suppliers.%Size()
    for n=1:1:..%seriesCount {
        set row=data.suppliers.%Get(n-1)
        set ..%seriesNames(n)=row.name
        set ..%data(n,"Received")=row.received,..%data(n,"OnTime")=row."on_time"
        set ..%data(n,"Late")=row.received-row."on_time"
        set ..%data(n,"Rate")=$fnumber(row.percent,"",1)_"%"
    }
    quit 1
}
}
