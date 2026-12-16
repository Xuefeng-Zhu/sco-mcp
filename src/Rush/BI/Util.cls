/// Settings the BI views share. Both are the values setup stored for the running snapshot.
Class Rush.BI.Util Extends %RegisteredObject
{

/// Snapshot date (default 2026-12-11) as a SQL DATE: Rush_BI.Today()
ClassMethod Today() As %Date [ SqlName = Today, SqlProc ]
{
    quit $zdateh($get(^Rush("today"),"2026-12-11"),3)
}

/// Humidity alert threshold in percent RH (default 75): Rush_BI.Threshold()
ClassMethod Threshold() As %Integer [ SqlName = Threshold, SqlProc ]
{
    quit +$get(^Rush("limit"),75)
}

/// Write every row of the given Rush_BI views (comma-separated) to a JSON file with column
/// names and ODBC types. bi/export.py calls this and turns the result into CSV and XLSX.
ClassMethod Export(file As %String, views As %String) [ Language = python ]
{
    import iris, json
    out = {}
    for view in views.split(","):
        if not view.isidentifier():
            raise ValueError("Bad view name " + view)
        st = iris.cls("%SQL.Statement")._New()
        st._SelectMode = 1  # ODBC display of dates and timestamps
        sc = st._Prepare("SELECT * FROM Rush_BI." + view)
        if sc != 1:
            raise RuntimeError(view + ": " + iris.cls("%SYSTEM.Status").GetErrorText(sc))
        rs = st._Execute()
        if rs._SQLCODE < 0:
            raise RuntimeError(view + ": SQLCODE " + str(rs._SQLCODE) + " " + str(rs._Message))
        cols = rs._GetMetadata().columns
        n = cols.Count()
        rows = []
        while rs._Next():
            rows.append([None if rs._GetData(i) == "" else rs._GetData(i) for i in range(1, n + 1)])
        out[view] = {"columns": [cols.GetAt(i).colName for i in range(1, n + 1)],
                     "types": [cols.GetAt(i).ODBCType for i in range(1, n + 1)], "rows": rows}
    with open(file, "w") as stream:
        json.dump(out, stream, default=str)
}

}
