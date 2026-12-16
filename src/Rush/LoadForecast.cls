/// One queued operation serializes whole weeks. No partial week is published.
Class Rush.LoadForecast Extends Ens.BusinessOperation
{
Parameter INVOCATION = "Queue";

XData MessageMap
{
<MapItems>
  <MapItem MessageType="Rush.ForecastBatch"><Method>Load</Method></MapItem>
</MapItems>
}

Method Load(request As Rush.ForecastBatch, Output response As Ens.Response) As %Status
{
    set response=##class(Ens.Response).%New()
    set sc=1
    try {
        set total=request.Readings.Count()
        if (total=0)!(total#7) throw ##class(%Exception.General).%New("Incomplete warehouse week")
        for i=1:1:total {
            set row=request.Readings.GetAt(i)
            if $data(seen(row.Location,row.Day)) throw ##class(%Exception.General).%New("Duplicate forecast day")
            set seen(row.Location,row.Day)=1
            $$$ThrowOnError(##class(Rush.MapForecast).Transform(row,.target))
            set records(i)=target
        }
        $$$ThrowOnError(..CommitWeek(.records,total,row.Threshold,request.Fetched))
        if $get(^Rush("dirty")) {
            $$$ThrowOnError(##class(%DeepSee.Utils).%BuildCube("RushWeather"))
            kill ^Rush("dirty")
        }
    } catch ex {
        set sc=ex.AsStatus()
    }
    quit sc
}

ClassMethod CommitWeek(ByRef records, total As %Integer, threshold As %Integer, fetched As %String = "") As %Status
{
    set sc=1
    tstart
    try {
        &sql(SELECT COUNT(*) INTO :count FROM SC_Data.RushForecast)
        if SQLCODE<0 throw ##class(%Exception.SQL).CreateFromSQLCODE(SQLCODE,%msg)
        set changed=(count'=total)
        for i=1:1:total {
            set r=records(i),key=r.uid
            &sql(SELECT humidity,risk INTO :prior,:state FROM SC_Data.RushForecast WHERE uid=:key)
            if SQLCODE<0 throw ##class(%Exception.SQL).CreateFromSQLCODE(SQLCODE,%msg)
            if SQLCODE=100 set prior=-1,state=""
            if (prior'=r.humidity)!(state'=r.risk) set changed=1
            // A completed inspection covers unchanged or falling humidity.
            if (r.risk="High")&&((state'="High")!(r.humidity>prior)) {
                $$$ThrowOnError(..Alert(r,threshold,prior=-1))
            }
        }
        if changed {
            &sql(DELETE FROM SC_Data.RushForecast)
            if SQLCODE<0 throw ##class(%Exception.SQL).CreateFromSQLCODE(SQLCODE,%msg)
            for i=1:1:total {
                set r=records(i)
                $$$ThrowOnError(r.%Save())
            }
            set ^Rush("dirty")=1
        }
        // Publish provenance only after the mapped records passed validation.
        if changed!('$data(^Rush("integration"))) {
            set info={"transform":"Rush.MapForecast"}
            set info.model=$classname(r),info.readings=total
            set info.loaded=$translate($zdatetime($ztimestamp,3)," ","T")_"Z"
            set ^Rush("integration")=info.%ToJSON()
        }
        set ^Rush("weatherFetched")=fetched
        tcommit
    } catch ex {
        trollback 1
        set sc=ex.AsStatus()
    }
    quit sc
}

ClassMethod Alert(r As SC.Data.RushForecast, threshold As %Integer, first As %Boolean) As %Status
{
    set key=r.uid,site=r.warehouse,uid=$system.Util.CreateGUID()
    set description=r.forecastDay_" humidity "_r.humidity_"% exceeds "_threshold_"%. Check dry storage."
    // A first load after an upgrade must honor inspections already on file.
    &sql(SELECT COUNT(*) INTO :active FROM SC_Data.Issue WHERE source='RushWeather'
         AND triggerObjectId=:key AND (status<>'closed' OR (:first=1 AND description=:description)))
    if SQLCODE<0 quit $$$ERROR($$$GeneralError,"Issue lookup failed "_SQLCODE)
    if active quit 1
    &sql(INSERT INTO SC_Data.Issue (uid,description,impactedObjectType,impactedObjectId,
         issueCategory,status,severity,urgency,source,triggerType,triggerObjectId)
         VALUES (:uid,:description,'Location',:site,'Humidity','open',2,2,'RushWeather','externalEvent',:key))
    if SQLCODE<0 quit $$$ERROR($$$GeneralError,"Issue insert failed "_SQLCODE)
    quit 1
}
}
