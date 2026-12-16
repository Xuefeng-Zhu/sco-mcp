/// HTTP source for the SCO Data Integration pipeline. Only the operation writes data.
Class Rush.Weather Extends Ens.BusinessService
{
Parameter ADAPTER = "Ens.InboundAdapter";

Method OnProcessInput(pInput As %RegisteredObject, Output pOutput As %RegisteredObject) As %Status
{
    set sc=1
    try {
        set today=^Rush("today"),threshold=^Rush("limit")
        set rows={}.%FromJSON(..ReadWeek(today))
        set batch=##class(Rush.ForecastBatch).%New()
        for i=0:1:rows.%Size()-1 {
            set item=rows.%Get(i),reading=##class(Rush.Reading).%New()
            set reading.Location=item.%Get(0),reading.Day=item.%Get(1)
            set reading.Humidity=item.%Get(2),reading.Threshold=threshold
            do batch.Readings.Insert(reading)
        }
        $$$ThrowOnError(..SendRequestSync("Rush.LoadForecast",batch,.reply,45))
        set count=$increment(^Rush("polls"))
    } catch ex {
        set sc=ex.AsStatus()
    }
    quit sc
}

ClassMethod ReadWeek(today As %String) As %String [ Language = python ]
{
    import iris, json, os, runpy
    collect = runpy.run_path("/rush/src/forecast_feed.py")["collect"]
    sites = [row[0] for row in iris.sql.exec("SELECT uid FROM SC_Data.Location WHERE type='Warehouse'")]
    return json.dumps(collect(os.getenv("WEATHER_URL") or "http://weather:8080", today, sites))
}

ClassMethod Attach(reload As %Boolean) As %Status
{
    set production="SC.Core.BP.SCDefaultProduction"
    set sc=1
    // Recompiled hosts keep running the old routine until restarted. Pause only
    // our own hosts on reinstall, never the rest of the SCO production.
    for name="Rush.Weather","Rush.LoadForecast" {
        set prod=##class(Ens.Config.Production).%OpenId(production)
        set item=prod.FindItemByConfigName(name)
        if $isobject(item) {
            if item.ClassName'=name set sc=$$$ERROR($$$GeneralError,"Unexpected host for "_name) quit
            set pause=reload&&item.Enabled
            if item.Category'="Data Integration" {
                set item.Category="Data Integration"
                set sc=prod.%Save()
                quit:'sc
            }
            kill item,prod
            if pause set sc=##class(Ens.Director).EnableConfigItem(name,0)
            quit:'sc
        }
    }
    if 'sc quit sc
    // Start the receiving end before the source, also when upgrading a
    // checkout that already has the former single Rush.Weather service.
    for name="Rush.LoadForecast","Rush.Weather" {
        set prod=##class(Ens.Config.Production).%OpenId(production)
        set item=prod.FindItemByConfigName(name)
        if $isobject(item) {
            set start='item.Enabled
            kill item,prod
            if start set sc=##class(Ens.Director).EnableConfigItem(name,1)
        } else {
            kill item,prod
            set interval=$select(name="Rush.Weather":60,1:"")
            set sc=##class(SC.Core.Util.SCDefaultProductionUtil).AddBusinessItem(production,name,name,"Data Integration",1,0,1,"Holiday Rush humidity",interval)
        }
        quit:'sc
    }
    quit sc
}
}
