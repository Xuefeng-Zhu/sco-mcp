/// A standalone library catalogue with no hand-written docs routes.
Class Examples.Library Extends Rush.AutoDocs
{
Parameter DocsTitle = "Library catalogue";
XData UrlMap
{
<Routes>
<Route Url="/books/:isbn/loans/:day" Method="GET" Call="Loans"/>
</Routes>
}

/// Look up library loans by ISBN and date
ClassMethod Loans(isbn As %String, day As %Date) As %Status
{
    set %response.ContentType="application/json"
    write "[]"
    quit 1
}
}
