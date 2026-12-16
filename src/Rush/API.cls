Class Rush.API Extends %CSP.REST
{
Parameter UseSession = 0;
XData UrlMap
{
<Routes>
<Route Url="/" Method="GET" Call="Home"/>
<Route Url="/api/:action" Method="GET" Call="Read"/>
<Route Url="/api/create_issue" Method="POST" Call="Create"/>
</Routes>
}

ClassMethod Home() As %Status
{
    set %response.ContentType="text/html"
    set file=##class(%Stream.FileCharacter).%New()
    do file.LinkToFile("/rush/src/index.html")
    do file.OutputToDevice()
    quit 1
}

ClassMethod Read(action As %String) As %Status
{
    if action="create_issue" set %response.Status="405 Method Not Allowed" quit 1
    set today=^Rush("today")
    if action="next_lot" set today=$get(%request.Data("today",1),today)
    quit ..Send(##class(Rush.Service).Query(action,today,^Rush("limit"),$get(%request.Data("product",1)),$get(%request.Data("location",1))))
}

ClassMethod Create() As %Status
{
    try {
        set obj={}.%FromJSON(%request.Content)
        set valid=(obj.%GetTypeOf("location")="string")&&(obj.%GetTypeOf("description")="string")
    } catch ex {
        set valid=0
    }
    if '$get(valid) quit ..Send("{""error"":""Expected JSON strings for location and description""}")
    quit ..Send(##class(Rush.Service).Query("create_issue",^Rush("today"),^Rush("limit"),"",obj.location,obj.description))
}

ClassMethod Send(body As %String) As %Status
{
    set %response.ContentType="application/json"
    if body["""error"":" set %response.Status="400 Bad Request"
    write body
    quit 1
}
}
