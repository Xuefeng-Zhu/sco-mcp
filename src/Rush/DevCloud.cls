/// InterSystems Developer Cloud post-start hook. IRIS init method:
///   SC:##class(Rush.DevCloud).Init()
/// The Dockerfile already loaded the snapshot and built the cubes, so this only waits for
/// the SC production, refreshes the humidity forecast and Issues once, and applies
/// optional variables (SNAPSHOT_DATE, HUMIDITY_THRESHOLD, RUSH_ADMIN_PASSWORD).
Class Rush.DevCloud Extends %RegisteredObject
{

ClassMethod Init() As %Status
{
    set sc=1
    try {
        if '$get(^Rush("loaded")) throw ##class(%Exception.General).%New("Rush","NoData",,"Snapshot not baked into the image")
        set today=$system.Util.GetEnviron("SNAPSHOT_DATE") set:today="" today=$get(^Rush("today"),"2026-12-11")
        set limit=$system.Util.GetEnviron("HUMIDITY_THRESHOLD") set:limit="" limit=$get(^Rush("limit"),75)
        do ##class(Rush.Install).Validate(today,limit)
        set ^Rush("today")=today,^Rush("limit")=+limit
        set password=$system.Util.GetEnviron("RUSH_ADMIN_PASSWORD")
        if password'="" $$$ThrowOnError(..AdminPassword(password))
        for i=1:1:180 quit:##class(Ens.Director).IsProductionRunning()  hang 1
        if '##class(Ens.Director).IsProductionRunning() $$$ThrowOnError(##class(Ens.Director).StartProduction("SC.Core.BP.SCDefaultProduction"))
        $$$ThrowOnError(##class(Rush.Install).StartWeather())
        set ^Rush("devcloud","init")=$zdatetime($ztimestamp,3)_" UTC"
    } catch ex {
        set sc=ex.AsStatus()
    }
    quit sc
}

/// Fail the image build before deployment if the installed routes or inputs are missing.
ClassMethod VerifyBuild() As %Boolean [ Language = python ]
{
    import iris, json, runpy
    load = json.loads(iris.gref("^Rush")["integration"])
    if load["model"] != "SC.Data.RushForecast" or load["readings"] != 7:
        raise ValueError("Missing SCO Data Integration batch")
    spec = json.loads(iris.cls("Rush.API").CurrentSpec())
    paths = spec["paths"]
    if len(paths) != 9 or "security" in spec or any(set(item) != {"get"} for item in paths.values()):
        raise ValueError("Unexpected public API surface")
    if [p["name"] for p in paths["/next_lot"]["get"]["parameters"]] != ["product", "location", "today"]:
        raise ValueError("Missing next_lot query metadata")
    trial = json.loads(iris.cls("Rush.Service").Query("simulate_replenishment","2026-12-11",75,"","","",0,"committed","20","priority","","1"))
    if trial["blocked"] != 13 or trial["additional_ready"] != 10:
        raise ValueError("Unexpected Monday allocation")
    points = trial["curve"]["points"]
    if len(points) != 51 or points[5]["priority"] != 120 or points[6]["priority"] != 119:
        raise ValueError("Unexpected replenishment curve")
    rules = ("priority","same_day","most_orders")
    if [next(p["packs"] for p in points if p[k] >= 135) for k in rules] != [35,35,33]:
        raise ValueError("Unexpected first quantity for 135 orders")
    from datetime import date
    summarize = runpy.run_path("/rush/src/humidity.py")["summarize"]
    rows = summarize(date(2026, 12, 11), 75, {"LOC-WARE-001"})
    if [row["high_days"] for row in rows] != [8, 5, 1]:
        raise ValueError("Unexpected warehouse humidity history")
    return True
}

ClassMethod AdminPassword(password As %String) As %Status [ Private ]
{
    new $namespace
    zn "%SYS"
    set p("Password")=password,p("ChangePassword")=0,p("PasswordNeverExpires")=1
    quit ##class(Security.Users).Modify("superuser",.p)
}

/// Build time only: replace the well-known starter passwords with random ones so the
/// public Management Portal cannot be opened with SYS. CSPSystem (web gateway) is kept.
ClassMethod LockStarterAccounts() As %Status
{
    new $namespace
    zn "%SYS"
    set sc=1
    for name="superuser","_SYSTEM","Admin","SuperUser" {
        continue:'##class(Security.Users).Exists(name)
        kill p
        set p("Password")=##class(%SYSTEM.Encryption).Base64Encode(##class(%SYSTEM.Encryption).GenCryptRand(24))
        set p("ChangePassword")=0
        set sc=$system.Status.AppendStatus(sc,##class(Security.Users).Modify(name,.p))
    }
    quit sc
}

}
