/// Opt in by deriving a REST dispatch class from Rush.AutoDocs.
/// Documentation follows the installed UrlMap and method definitions on each GET.
Class Rush.AutoDocs Extends %CSP.REST [ Abstract ]
{

/// Restrict discovery to an API subtree when the dispatch class also serves a UI.
Parameter DocsPrefix = "";
Parameter DocsServer = ".";
Parameter DocsTitle = "";
Parameter DocsSchemas = "";

ClassMethod OnPreDispatch(pUrl As %String, pMethod As %String, ByRef pContinue As %Boolean) As %Status
{
    set pContinue=1
    if pMethod'="GET" quit 1
    set prefix=..#DocsPrefix
    if $extract(pUrl,1,$length(prefix))'=prefix quit 1
    set path=$extract(pUrl,$length(prefix)+1,*)
    if (path'="/docs")&&(path'="/docs/")&&(path'="/openapi.json")&&(path'="/swagger/swagger-ui.css")&&(path'="/swagger/swagger-ui-bundle.js") quit 1
    set pContinue=0
    if path="/openapi.json" {
        set %response.ContentType="application/json"
        do %response.SetHeader("Cache-Control","no-store")
        write ..CurrentSpec()
        quit 1
    }
    if path="/swagger/swagger-ui.css" quit ..Asset("swagger/swagger-ui.css","text/css")
    if path="/swagger/swagger-ui-bundle.js" quit ..Asset("swagger/swagger-ui-bundle.js","application/javascript")
    quit ..Asset("docs.html","text/html")
}

ClassMethod CurrentSpec() As %String
{
    quit ..Specification($classname(),..#DocsPrefix,..#DocsServer,..#DocsTitle,..#DocsSchemas)
}

ClassMethod Specification(dispatch As %String, prefix As %String, server As %String, title As %String, schemas As %String) As %String [ Language = python ]
{
    import iris, json, os, runpy
    from pathlib import Path
    root = Path("/rush/src")
    urlmap = iris.cls("%Dictionary.XDataDefinition")._OpenId(dispatch+"||UrlMap").Data
    urlmap.Rewind()
    routes = urlmap.Read(3600000)
    methods = {name: (args or "", doc or "") for name, args, doc in iris.sql.exec(
        "SELECT Name, FormalSpec, Description FROM %Dictionary.MethodDefinition WHERE Parent = ?", dispatch)}
    generate = runpy.run_path(str(root / "autodocs.py"))["generate"]
    spec = generate(routes, methods, title=title or dispatch, server=server, prefix=prefix,
                    schemas=json.loads((root / schemas).read_text()) if schemas else {},
                    public=os.getenv("RUSH_PUBLIC") == "1", readonly=os.getenv("RUSH_PUBLIC") == "1" or os.getenv("RUSH_READ_ONLY") == "1")
    return json.dumps(spec, separators=(",", ":"))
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
}
