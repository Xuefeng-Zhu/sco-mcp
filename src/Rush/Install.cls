Class Rush.Install Extends %RegisteredObject
{
ClassMethod Web() As %Status
{
    new $namespace
    zn "%SYS"
    set app("NameSpace")="SC",app("DispatchClass")="Rush.API",app("AutheEnabled")=32,app("Enabled")=1
    if ##class(Security.Applications).Exists("/rush") quit ##class(Security.Applications).Modify("/rush",.app)
    quit ##class(Security.Applications).Create("/rush",.app)
}

ClassMethod Run() As %Status
{
    set ^Rush("today")=$system.Util.GetEnviron("SNAPSHOT_DATE")
    set ^Rush("limit")=+$system.Util.GetEnviron("HUMIDITY_THRESHOLD")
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
    quit ##class(Rush.Weather).Attach()
}
}
