"""Exercise the actual MCP wire protocol with the Python SDK."""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
import os

expected = {"simulate_replenishment", "do_this_first", "supplier_on_time", "next_lot", "expiring_inventory", "late_sales_orders",
            "revenue_by_product", "list_issues", "humidity_risk"}


async def main():
    if "--stdio" in sys.argv:
        transport = stdio_client(StdioServerParameters(command=sys.executable,
                                 args=["server.py"], env=dict(os.environ)))
    else:
        transport = streamable_http_client("http://127.0.0.1:8000/mcp")
    async with transport as streams, ClientSession(*streams[:2]) as client:
        info = await client.initialize()
        print(info.serverInfo.name, info.protocolVersion)
        tools = (await client.list_tools()).tools
        print("tools", [t.name for t in tools])
        names = {t.name for t in tools}
        assert {t.name for t in tools if t.annotations.readOnlyHint} == expected
        assert names == (expected | {"create_issue"} if "--write" in sys.argv else expected)
        for tool in tools:
            args = {"product":"PART004"} if tool.name == "next_lot" else {}
            if tool.name == "humidity_risk" and "--live" in sys.argv:
                args = {"live":True}
            if tool.name == "create_issue":
                args = {"location":"LOC-WARE-001","description":"Inspect packaging"}
            result = await client.call_tool(tool.name, args)
            assert not result.isError, result
            print(tool.name, json.dumps(args), json.dumps(result.structuredContent))
            assert result.structuredContent
            if tool.name == "simulate_replenishment":
                assert result.structuredContent["blocked"] == 23
                trial = await client.call_tool(tool.name, {"basis":"requested", "extra_packs":50})
                assert trial.structuredContent["blocked"] == 6
                lot = result.structuredContent["eligible_lots"][0]["id"]
                for strategy,ready in zip(["priority","same_day","most_orders"],[119,121,122]):
                    trial = await client.call_tool(tool.name, {"extra_packs":6,"strategy":strategy})
                    assert trial.structuredContent["ready"] == ready
                trial = await client.call_tool(tool.name, {"hold_lot":lot,"extra_packs":50})
                assert trial.structuredContent["ready"] == 133
            if args.get("live"):
                assert result.structuredContent["live"]["status"] == "ok"
                assert len(result.structuredContent["live"]["forecast"]) == 7


asyncio.run(main())
