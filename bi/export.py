#!/usr/bin/env python3
"""Export the Rush_BI views to bi/data/*.csv and bi/data/sam-monday.xlsx for Tableau.

Run from the clone after ./setup.sh, with the Compose stack up:  python3 bi/export.py
Standard library only. Rush.BI.Util.Export runs the queries inside the sco container (Embedded Python).
"""
import csv
import json
import subprocess
import sys
import zipfile
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
VIEWS = ["SupplierOnTime", "LateShipments", "SupplyShipments", "ExpiringLots", "HumidityAlerts"]
DUMP = "/tmp/rush-bi.json"


def fetch(views):
    """Run Rush.BI.Util.Export in the SC namespace and read its JSON back."""
    compose = ["docker", "compose", "exec", "-T", "sco"]
    script = f'do ##class(Rush.BI.Util).Export("{DUMP}","{",".join(views)}") write "EXPORT"_"OK",! halt\n'
    run = subprocess.run([*compose, "iris", "session", "IRIS", "-U", "SC"], cwd=ROOT,
                         input=script, capture_output=True, text=True)
    if run.returncode or "EXPORTOK" not in run.stdout:
        sys.exit("Export failed:\n" + run.stdout[-2000:] + run.stderr[-2000:])
    dump = subprocess.run([*compose, "cat", DUMP], cwd=ROOT, check=True, capture_output=True, text=True)
    return json.loads(dump.stdout)


# ODBC types: 9/91 date, 11/93 timestamp, 2/3/4/5/6/7/8/-5/-6 numeric
DATE_TYPES, TS_TYPES = {9, 91}, {11, 93}
NUM_TYPES = {2, 3, 4, 5, 6, 7, 8, -5, -6}


def cell(value, odbc):
    if value is None:
        return None
    if odbc in NUM_TYPES:
        return float(value) if isinstance(value, str) else value
    if odbc in DATE_TYPES:
        return date.fromisoformat(str(value)[:10])
    if odbc in TS_TYPES:
        return datetime.fromisoformat(str(value)[:19])
    return str(value)


def col_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def excel_serial(v):
    base = datetime(1899, 12, 30)
    if isinstance(v, datetime):
        return (v - base).total_seconds() / 86400
    return (datetime(v.year, v.month, v.day) - base).days


def write_xlsx(path, sheets):
    """Minimal OOXML workbook: one sheet per view, header row, typed numbers and dates."""
    def sheet_xml(columns, rows):
        lines = []
        for r, values in enumerate([columns] + rows, 1):
            cells = []
            for c, v in enumerate(values, 1):
                ref = f"{col_letter(c)}{r}"
                if v is None:
                    continue
                if r > 1 and isinstance(v, datetime):
                    cells.append(f'<c r="{ref}" s="2"><v>{excel_serial(v)}</v></c>')
                elif r > 1 and isinstance(v, date):
                    cells.append(f'<c r="{ref}" s="1"><v>{excel_serial(v)}</v></c>')
                elif r > 1 and isinstance(v, (int, float)) and not isinstance(v, bool):
                    cells.append(f'<c r="{ref}"><v>{v}</v></c>')
                else:
                    cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>')
            lines.append(f'<row r="{r}">{"".join(cells)}</row>')
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f'<sheetData>{"".join(lines)}</sheetData></worksheet>')

    names = list(sheets)
    ns = "http://schemas.openxmlformats.org"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="{ns}/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                      for i in range(1, len(names) + 1)) + '</Types>')
        z.writestr("_rels/.rels",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{ns}/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{ns}/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="{ns}/spreadsheetml/2006/main" '
            f'xmlns:r="{ns}/officeDocument/2006/relationships"><sheets>'
            + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(names, 1))
            + '</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{ns}/package/2006/relationships">'
            + "".join(f'<Relationship Id="rId{i}" Type="{ns}/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
                      for i in range(1, len(names) + 1))
            + f'<Relationship Id="rId{len(names)+1}" Type="{ns}/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="{ns}/spreadsheetml/2006/main">'
            '<numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy-mm-dd hh:mm"/></numFmts>'
            '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
            '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="14" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
            '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>'
            '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
            '</styleSheet>')
        for i, n in enumerate(names, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", sheet_xml(*sheets[n]))


def main(out_dir=None):
    out = Path(out_dir or ROOT / "bi" / "data")
    out.mkdir(parents=True, exist_ok=True)
    data = fetch(VIEWS)
    sheets = {}
    for view in VIEWS:
        d = data[view]
        rows = [[cell(v, t) for v, t in zip(r, d["types"])] for r in d["rows"]]
        with (out / f"{view}.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(d["columns"])
            for r in rows:
                w.writerow(["" if v is None else (v.isoformat(sep=" ") if isinstance(v, datetime) else v) for v in r])
        sheets[view] = (d["columns"], rows)
        print(f"{view}: {len(rows)} rows")
    write_xlsx(out / "sam-monday.xlsx", sheets)
    print(f"Wrote {out}/*.csv and {out}/sam-monday.xlsx")
    return data


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
