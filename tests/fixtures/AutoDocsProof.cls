/// Minimal dispatch class for testing automatic documentation in a scratch namespace.
Class Examples.AutoDocsProof Extends Rush.AutoDocs
{
XData UrlMap
{
<Routes>
<Route Url="/bins/:bin" Method="GET" Call="Lookup"/>
</Routes>
}

/// Look up a warehouse bin
ClassMethod Lookup(bin As %Integer) As %Status
{
    set %response.ContentType="application/json"
    set result={},result.bin=+bin
    write result.%ToJSON()
    quit 1
}
}
