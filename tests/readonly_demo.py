"""Read-only deployment check. Usage: python tests/readonly_demo.py https://…/rush/"""
import json
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from openapi_schema_validator import OAS30Validator
from openapi_spec_validator import validate

base = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:52774/rush/"

def read(path, data=None):
    req = Request(base+path, data=None if data is None else json.dumps(data).encode(),
                  headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream"})
    with urlopen(req,timeout=30) as response:
        return json.load(response)

def rpc(method, **params):
    return read("mcp",dict(jsonrpc="2.0",id=1,method=method,params=params))

spec = read("api/openapi.json")
validate(spec)
tools = rpc("tools/list")["result"]["tools"]
assert len(tools)==len(spec["paths"])==9 and "security" not in spec
assert all(t["annotations"]["readOnlyHint"] for t in tools)
assert set(spec["paths"])=={"/"+t["name"] for t in tools}
for tool in tools:
    name=tool["name"]
    path=spec["paths"]["/"+name]
    assert set(path)=={"get"}
    args={"product":"PART004"} if name=="next_lot" else {}
    output=read("api/"+name+("?product=PART004" if args else ""))
    OAS30Validator(path["get"]["responses"]["200"]["content"]["application/json"]["schema"]).validate(output)
    assert rpc("tools/call",name=name,arguments=args)["result"]["structuredContent"]==output
    print(name,"OK")
for basis,extra,count in [("committed",20,13),("committed",50,0),("requested",50,6),("requested",63,0)]:
    trial=read(f"api/simulate_replenishment?basis={basis}&extra_packs={extra}")
    assert trial["blocked"]==count and trial["calls"][0]["name"]=="Cocoa Ridge Chocolatiers"
    assert trial==rpc("tools/call", name="simulate_replenishment",arguments=dict(basis=basis,extra_packs=extra))["result"]["structuredContent"]
for strategy,expected in zip(["priority","same_day","most_orders"],[119,121,122]):
    trial=read("api/simulate_replenishment?extra_packs=6&strategy="+strategy)
    assert trial["ready"]==expected
    assert trial==rpc("tools/call",name="simulate_replenishment",arguments=dict(strategy=strategy,extra_packs=6))["result"]["structuredContent"]
lot=trial["eligible_lots"][0]["id"]
held=read("api/simulate_replenishment?extra_packs=50&hold_lot="+lot)
assert held["ready"]==133 and held["ready_without_hold"]==140
assert held==rpc("tools/call",name="simulate_replenishment",arguments=dict(extra_packs=50,hold_lot=lot))["result"]["structuredContent"]
assert rpc("tools/call",name="simulate_replenishment",arguments={"hold_lot":"missing"})["result"]["isError"]
for bad in ({"strategy":"bad"},{"hold_lot":False},{"basis":"unknown"},{"extra_packs":-1},{"extra_packs":True},{"extra_packs":1.25},{"unexpected":0}):
    assert rpc("tools/call",name="simulate_replenishment",arguments=bad)["error"]["code"]==-32602
for name in ("create_issue","close_issue"):
    try:
        read("api/"+name,{})
    except HTTPError as error:
        assert error.code==403
    else:
        raise AssertionError(name)
print("All nine schemas, MCP parity, invalid inputs and both write guards passed.")
