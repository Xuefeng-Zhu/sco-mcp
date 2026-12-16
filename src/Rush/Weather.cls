Class Rush.Weather Extends Ens.BusinessService
{
Parameter ADAPTER = "Ens.InboundAdapter";

Method OnProcessInput(pInput As %RegisteredObject, Output pOutput As %RegisteredObject) As %Status
{
    set sc=1
    try {
        do ..Poll(^Rush("today"),^Rush("limit"))
        if $get(^Rush("dirty")) {
            set sc=##class(%DeepSee.Utils).%BuildCube("RushWeather")
            if 'sc throw ##class(%Exception.StatusException).CreateFromStatus(sc)
            kill ^Rush("dirty")
        }
        set ^Rush("polls")=$increment(^Rush("count"))
    } catch ex {
        set sc=ex.AsStatus()
    }
    quit sc
}

ClassMethod Poll(today As %String, threshold As %Integer) [ Language = python ]
{
    import iris, json, urllib.parse, urllib.request, uuid
    days = []
    for (site,) in iris.sql.exec("SELECT uid FROM SC_Data.Location WHERE type='Warehouse'"):
        args = urllib.parse.urlencode(dict(start=today,location=site))
        with urllib.request.urlopen("http://weather:8080/forecast?"+args,timeout=5) as res:
            for item in json.load(res):
                rh = item["humidity"]
                days.append((site,item["day"],rh,"High" if rh>threshold else "Normal"))
    if not days:
        raise ValueError("No warehouse forecast")
    iris.tstart()
    try:
        current = sorted(tuple(row) for row in iris.sql.exec("SELECT Warehouse,ForecastDay,Humidity,Risk FROM Rush.Forecast"))
        if sorted(days) != current:
            if current: iris.sql.exec("DELETE FROM Rush.Forecast")
            for row in days:
                iris.sql.exec("INSERT INTO Rush.Forecast (Warehouse,ForecastDay,Humidity,Risk) VALUES (?,?,?,?)",*row)
            iris.gref("^Rush")["dirty"]=1
        for site,day,rh,risk in days:
            if risk != "High":
                continue
            key = site+"/"+day
            existing = iris.sql.exec("""SELECT COUNT(*) FROM SC_Data.Issue WHERE triggerObjectId=?
                           AND source='RushWeather' AND status<>'closed'""",key)
            if next(iter(existing))[0] == 0:
                iris.sql.exec("""INSERT INTO SC_Data.Issue (uid,description,impactedObjectType,impactedObjectId,
                    issueCategory,status,severity,urgency,source,triggerType,triggerObjectId)
                    VALUES (?,?,'Location',?,'Humidity','open',2,2,'RushWeather','externalEvent',?)""",
                    str(uuid.uuid4()),f"{day} humidity {rh}% exceeds {threshold}%. Check dry storage.",site,key)
        iris.tcommit()
    except Exception:
        import traceback
        print(traceback.format_exc(),flush=True)
        iris.trollback()
        raise
}

ClassMethod Attach() As %Status
{
    set prod=##class(Ens.Config.Production).%OpenId("SC.Core.BP.SCDefaultProduction")
    if '$isobject(prod.FindItemByConfigName("Rush.Weather")) {
        set item=##class(Ens.Config.Item).%New()
        set item.Name="Rush.Weather",item.ClassName="Rush.Weather",item.Enabled=1,item.PoolSize=1
        do prod.Items.Insert(item)
        set sc=prod.%Save()
        if 'sc quit sc
        set sc=##class(Ens.Director).SetItemSettingValue("Rush.Weather","Adapter","CallInterval",60)
        if 'sc quit sc
    }
    quit ##class(Ens.Director).UpdateProduction()
}
}
