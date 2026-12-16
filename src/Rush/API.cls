Class Rush.API Extends %CSP.REST
{
Parameter UseSession = 0;
XData UrlMap
{
<Routes>
<Route Url="/" Method="GET" Call="Home"/>
<Route Url="/api/do_this_first" Method="GET" Call="DoThisFirst"/>
<Route Url="/api/next_lot" Method="GET" Call="NextLot"/>
<Route Url="/api/supplier_on_time" Method="GET" Call="SupplierOnTime"/>
<Route Url="/api/expiring_inventory" Method="GET" Call="ExpiringInventory"/>
<Route Url="/api/late_sales_orders" Method="GET" Call="LateSalesOrders"/>
<Route Url="/api/revenue_by_product" Method="GET" Call="RevenueByProduct"/>
<Route Url="/api/humidity_risk" Method="GET" Call="HumidityRisk"/>
<Route Url="/api/list_issues" Method="GET" Call="ListIssues"/>
<Route Url="/api/docs" Method="GET" Call="Docs"/>
<Route Url="/api/openapi.json" Method="GET" Call="Spec"/>
<Route Url="/swagger/swagger-ui.css" Method="GET" Call="Styles"/>
<Route Url="/swagger/swagger-ui-bundle.js" Method="GET" Call="Script"/>
<Route Url="/api/docs/" Method="GET" Call="Docs"/>
<Route Url="/api/create_issue" Method="POST" Call="Create"/>
<Route Url="/mcp" Method="POST" Call="MCP"/>
<Route Url="/mcp" Method="GET" Call="MCPGet"/>
</Routes>
}

ClassMethod Home() As %Status
{
    quit ..Asset("index.html","text/html")
}

ClassMethod Asset(name As %String, mime As %String) As %Status
{
    set %response.ContentType=mime
    if mime["text/" {
        set file=##class(%Stream.FileCharacter).%New()
        set file.TranslateTable="UTF8"
    } else {
        set file=##class(%Stream.FileBinary).%New()
    }
    do file.LinkToFile("/rush/src/"_name)
    do file.OutputToDevice()
    quit 1
}

ClassMethod DoThisFirst() As %Status
{
    quit ..Read("do_this_first")
}

ClassMethod NextLot() As %Status
{
    quit ..Read("next_lot")
}

ClassMethod SupplierOnTime() As %Status
{
    quit ..Read("supplier_on_time")
}

ClassMethod ExpiringInventory() As %Status
{
    quit ..Read("expiring_inventory")
}

ClassMethod LateSalesOrders() As %Status
{
    quit ..Read("late_sales_orders")
}

ClassMethod RevenueByProduct() As %Status
{
    quit ..Read("revenue_by_product")
}

ClassMethod HumidityRisk() As %Status
{
    quit ..Read("humidity_risk")
}

ClassMethod ListIssues() As %Status
{
    quit ..Read("list_issues")
}

ClassMethod Docs() As %Status
{
    quit ..Asset("docs.html","text/html")
}

ClassMethod Spec() As %Status
{
    quit ..Asset("openapi.json","application/json")
}

ClassMethod Styles() As %Status
{
    quit ..Asset("swagger/swagger-ui.css","text/css")
}

ClassMethod Script() As %Status
{
    quit ..Asset("swagger/swagger-ui-bundle.js","application/javascript")
}

ClassMethod Read(action As %String) As %Status
{
    set today=^Rush("today")
    if action="next_lot" set today=$get(%request.Data("today",1),today)
    quit ..Send(##class(Rush.Service).Query(action,today,^Rush("limit"),$get(%request.Data("product",1)),$get(%request.Data("location",1))))
}

ClassMethod Create() As %Status
{
    if $system.Util.GetEnviron("RUSH_READ_ONLY")=1 {
        set %response.Status="403 Forbidden",%response.ContentType="application/json"
        write "{""error"":""Read-only demo""}"
        quit 1
    }
    try {
        set obj={}.%FromJSON(%request.Content)
        set valid=(obj.%GetTypeOf("location")="string")&&(obj.%GetTypeOf("description")="string")
    } catch ex {
        set valid=0
    }
    if '$get(valid) quit ..Send("{""error"":""Expected JSON strings for location and description""}")
    quit ..Send(##class(Rush.Service).Query("create_issue",^Rush("today"),^Rush("limit"),"",obj.location,obj.description))
}

/// Streamable HTTP MCP endpoint (stateless, JSON responses, read-only tools).
ClassMethod MCP() As %Status
{
    set body=""
    if $isobject(%request.Content) { do %request.Content.Rewind() set body=%request.Content.Read(3000000) }
    set reply=##class(Rush.MCP).Handle(body)
    if reply="" set %response.Status="202 Accepted" quit 1
    set %response.ContentType="application/json"
    write reply
    quit 1
}

ClassMethod MCPGet() As %Status
{
    set %response.Status="405 Method Not Allowed"
    do %response.SetHeader("Allow","POST")
    quit 1
}

ClassMethod Send(body As %String) As %Status
{
    set %response.ContentType="application/json"
    if body["""error"":" set %response.Status="400 Bad Request"
    write body
    quit 1
}
}
