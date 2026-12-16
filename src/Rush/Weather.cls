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
        set count=$increment(^Rush("polls"))
    } catch ex {
        set sc=ex.AsStatus()
    }
    quit sc
}

ClassMethod Poll(today As %String, threshold As %Integer) [ Language = python ]
{
    import iris, json, os, urllib.parse, urllib.request, uuid
    from datetime import date, timedelta
    # WEATHER_URL=builtin (single-container Developer Cloud image) computes the same
    # series as weather/server.py in-process instead of calling the mock service.
    service = os.environ.get("WEATHER_URL") or "http://weather:8080"
    def builtin(site):
        start = date.fromisoformat(today)
        offset = 0 if site == "LOC-WARE-001" else sum(site.encode()) % 8
        return [{"location": site, "day": (start + timedelta(days=n)).isoformat(), "humidity": rh + offset}
                for n, rh in enumerate([62, 75, 81, 89, 78, 68, 60])]
    def fetch(site):
        if service == "builtin":
            return builtin(site)
        args = urllib.parse.urlencode(dict(start=today,location=site))
        with urllib.request.urlopen(service.rstrip("/")+"/forecast?"+args,timeout=5) as res:
            return json.load(res)
    days = []
    for (site,) in iris.sql.exec("SELECT uid FROM SC_Data.Location WHERE type='Warehouse'"):
        for item in fetch(site):
            rh = item["humidity"]
            days.append((site,item["day"],rh,"High" if rh>threshold else "Normal"))
    if not days:
        raise ValueError("No warehouse forecast")
    iris.tstart()
    try:
        current = sorted(tuple(row) for row in iris.sql.exec("SELECT Warehouse,ForecastDay,Humidity,Risk FROM Rush.Forecast"))
        # A completed inspection covers one continuous high-risk forecast.
        # Re-arm after a normal reading or an increase in humidity.
        previous = {(site,day):rh for site,day,rh,risk in current if risk == "High"}
        if sorted(days) != current:
            if current: iris.sql.exec("DELETE FROM Rush.Forecast")
            for row in days:
                iris.sql.exec("INSERT INTO Rush.Forecast (Warehouse,ForecastDay,Humidity,Risk) VALUES (?,?,?,?)",*row)
            iris.gref("^Rush")["dirty"]=1
        for site,day,rh,risk in days:
            if risk != "High":
                continue
            key = site+"/"+day
            covered = int(previous.get((site,day), -1) >= rh)
            existing = iris.sql.exec("""SELECT COUNT(*) FROM SC_Data.Issue WHERE triggerObjectId=?
                           AND source='RushWeather' AND (status<>'closed' OR ?=1)""",key,covered)
            if next(iter(existing))[0] == 0:
                iris.sql.exec("""INSERT INTO SC_Data.Issue (uid,description,impactedObjectType,impactedObjectId,
                    issueCategory,status,severity,urgency,source,triggerType,triggerObjectId)
                    VALUES (?,?,'Location',?,'Humidity','open',2,2,'RushWeather','externalEvent',?)""",
                    str(uuid.uuid4()),f"{day} humidity {rh}% exceeds {threshold}%. Check dry storage.",site,key)
        iris.tcommit()
    except Exception:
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
