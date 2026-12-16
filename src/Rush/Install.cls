Class Rush.Install Extends %RegisteredObject
{
ClassMethod Web() As %Status
{
    new $namespace
    zn "%SYS"
    set app("NameSpace")="SC",app("DispatchClass")="Rush.API",app("AutheEnabled")=32,app("Enabled")=1
    // RUSH_PUBLIC=1 (Developer Cloud image only): anonymous read-only demo. Rush.API
    // exposes fixed read routes, and RUSH_READ_ONLY=1 turns create_issue off.
    if $system.Util.GetEnviron("RUSH_PUBLIC")=1 set app("AutheEnabled")=64,app("MatchRoles")=":%All"
    if ##class(Security.Applications).Exists("/rush") quit ##class(Security.Applications).Modify("/rush",.app)
    quit ##class(Security.Applications).Create("/rush",.app)
}

ClassMethod Run() As %Status
{
    set today=$system.Util.GetEnviron("SNAPSHOT_DATE")
    set threshold=$system.Util.GetEnviron("HUMIDITY_THRESHOLD")
    do ..Validate(today,threshold)
    set ^Rush("today")=today,^Rush("limit")=+threshold
    if '$get(^Rush("loaded")) {
        tstart
        try {
            do ##class(Rush.Import).Load()
            set ^Rush("loaded")=1
            tcommit
        } catch ex {
            trollback
            throw ex
        }
    }
    set sc=##class(%DeepSee.Utils).%BuildCube("RushDelivery")
    if 'sc quit sc
    set sc=##class(Rush.Analytics).Register(0)
    if 'sc quit sc
    set sc=##class(Rush.Analytics).Register(1)
    if 'sc quit sc
    set ^Rush("dirty")=1
    quit ..StartWeather(1)
}

ClassMethod StartWeather(reload As %Boolean = 0) As %Status
{
    set previous=+$get(^Rush("polls"))
    set sc=##class(Rush.Weather).Attach(reload)
    if 'sc quit sc
    for i=1:1:90 quit:(+$get(^Rush("polls"))>previous)&&$data(^Rush("integration"))  hang 1
    if (+$get(^Rush("polls"))=previous)!('$data(^Rush("integration"))) quit $$$ERROR($$$GeneralError,"Forecast load timed out. Check the SC production event log.")
    quit 1
}

ClassMethod Validate(today As %String, threshold As %String) [ Language = python ]
{
    from datetime import date
    if date.fromisoformat(today).isoformat() != today:
        raise ValueError("SNAPSHOT_DATE must be YYYY-MM-DD")
    if not str(threshold).isdigit() or not 0 <= int(threshold) <= 100:
        raise ValueError("HUMIDITY_THRESHOLD must be an integer from 0 to 100")
}
}
