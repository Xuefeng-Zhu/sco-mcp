/// One row per decision. Read the same warehouse services used by the dispatch page.
Class Rush.ShiftKPI Extends %DeepSee.KPI
{
XData KPI [ XMLNamespace = "http://www.intersystems.com/deepsee/kpi" ]
{
<kpi name="Rush/Shift" sourceType="manual">
  <property name="Value"/>
  <property name="Context"/>
  <property name="Window"/>
  <property name="Action"/>
</kpi>
}

Method %OnExecute() As %Status
{
    set today=^Rush("today"),limit=^Rush("limit")
    set stock={}.%FromJSON(##class(Rush.Service).Query("expiring_inventory",today,limit))
    set late={}.%FromJSON(##class(Rush.Service).Query("late_sales_orders",today,limit))
    set weather={}.%FromJSON(##class(Rush.Service).Query("humidity_risk",today,limit))
    set days=0
    for i=0:1:weather."high_days".%Size()-1 {
        set entry=weather."high_days".%Get(i),days=days+entry.value
    }
    &sql(SELECT COUNT(*) INTO :alerts FROM SC_Data.Issue
         WHERE status='open' AND issueCategory='Humidity' AND source='RushWeather')
    if SQLCODE<0 quit $$$ERROR($$$GeneralError,"Cannot read humidity Issues")
    set plan={}.%FromJSON(##class(Rush.Service).Query("simulate_replenishment",today,limit))
    set action="Review stock"
    if plan.calls.%Size() set action="Call "_plan.calls.%Get(0).name
    set ..%seriesCount=5
    do ..Row(1,"Expiring stock",$select(stock.units:stock.percent_"%",1:"n/a"),$fnumber(stock.expiring,",")_" units","To "_stock.through,"Review lots")
    do ..Row(2,"Late sales orders",late.count,late."fully_shipped"_" shipped","As of "_today,(late.partial+late.unshipped)_" to finish")
    do ..Row(3,"High humidity",days,"Above "_limit_"%","Next 7 days","Check forecast")
    do ..Row(4,"Open alerts",alerts,"Dry storage","Open","Inspect stock")
    do ..Row(5,"Monday blocked",plan.blocked,plan.gap_" packs short","By "_plan."ship_by",action)
    quit 1
}

Method Row(n, label, value, context, period, action)
{
    set ..%seriesNames(n)=label
    set ..%data(n,"Value")=value,..%data(n,"Context")=context
    set ..%data(n,"Window")=period,..%data(n,"Action")=action
}
}
