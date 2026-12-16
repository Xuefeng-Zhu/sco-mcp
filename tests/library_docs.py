"""Compile a standalone fixture on a disposable SC instance and inspect its real dictionary."""
import json
import subprocess

def run(*args, **kwargs):
    return subprocess.run(["docker","compose",*args], check=True, text=True, **kwargs)

run("cp","tests/fixtures/Library.cls","sco:/tmp/Library.cls")
session = run("exec","-T","sco","iris","session","IRIS","-U","SC", capture_output=True,
              input='do $system.OBJ.Load("/tmp/Library.cls","ck")\nwrite !,"LIBSPEC=",##class(Examples.Library).CurrentSpec(),!\nhalt\n')
response = next((line for line in session.stdout.splitlines() if line.startswith("LIBSPEC=")), "")
assert response, session.stdout
spec=json.loads(response.split("=",1)[1])
assert spec["info"]["title"]=="Library catalogue"
assert list(spec["paths"])==["/books/{isbn}/loans/{day}"]
op=spec["paths"]["/books/{isbn}/loans/{day}"]["get"]
assert op["summary"]=="Look up library loans by ISBN and date"
assert [(p["name"],p["schema"]) for p in op["parameters"]]==[
    ("isbn",{"type":"string"}),("day",{"type":"string","format":"date"})]
print("Independent library dispatch generated from IRIS metadata.")
