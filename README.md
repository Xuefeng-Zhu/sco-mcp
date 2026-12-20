# SCO MCP · Holiday Rush

## TL;DR

**Why can one more pack delay a customer?** Open the [live Monday plan in SCO MCP 1.2.1](https://sco-mcp.developer.iris-cloud.app/rush/#rescue). Select **Date & ID +5 → +6** below the chart. Ready orders fall from 120 to 119. CUST005 and CUST008 each lose a slot while one other order becomes ready.

**How many packs will get 135 orders out?** Set **Target orders** to **135** with no inspection hold. Date & ID and Small by date first reach the target at 35 extra packs. Select **Max protected +33 packs** to reach it with two fewer. Review which orders change before promising a delivery.

On December 11, Sam is **50 candy cane packs short** for Monday. A delivery could bring all 140 orders within reach. If Sam also holds the first eligible gingerbread lot for inspection, only **133** are ready. [Ask SCO MCP in your browser](https://sco-mcp.developer.iris-cloud.app/rush/#ask) to see the evidence from InterSystems Supply Chain Orchestrator. No login or chat client required.

[Try the plan](https://sco-mcp.developer.iris-cloud.app/rush/#rescue) · [Watch the full demo (4:30)](https://youtu.be/BZcoOkhq_qc) · [Run from GitHub](#clean-install) with `./setup.sh` on x86-64 Linux and Docker Compose v2.

Jump to [supplier delays](https://youtu.be/BZcoOkhq_qc?t=15), [lot selection](https://youtu.be/BZcoOkhq_qc?t=50), [humidity and Data Integration](https://youtu.be/BZcoOkhq_qc?t=85), [live weather](https://youtu.be/BZcoOkhq_qc?t=120), [DeepSee](https://youtu.be/BZcoOkhq_qc?t=150), [MCP](https://youtu.be/BZcoOkhq_qc?t=175) or the [Monday Rescue Plan](https://youtu.be/BZcoOkhq_qc?t=200).

## Three-minute guide for judges

**First 30 seconds · Ask a question.** Choose **Who should I call?** in [Ask SCO MCP](https://sco-mcp.developer.iris-cloud.app/rush/#ask). Cocoa Ridge has 440 packs in transit and 23 orders at stake. Expand **Inspect MCP request and response** for the actual JSON-RPC exchange with `/rush/mcp`. Each preset calls a read-only tool and leaves the planner alone. **Which lot ships Monday?** returns 50 units expiring January 14. The lot with 93 units expiring January 4 passes on December 11 but has exactly 21 days left on Monday, one day too few.

**Next minute · Choose who ships.** In [Monday Rescue Plan](https://sco-mcp.developer.iris-cloud.app/rush/#rescue), keep **Committed ship date**. Sam has 70 packs and needs 120. Try **+5** then **+6**. Date & ID drops from 120 to 119 ready because the earlier orders consume a different mix of stock. At **+6**, Small by date fills **121** and Max protected fills **122**. Choose **+20** and **Max protected**. Open **Which orders change?** to see why four gains and two displacements mean just two more ready than Date & ID (129 vs 127).

**Next 30 seconds · Combine risks.** Select **Date & ID**, **+50**, then hold the **50-pack** gingerbread lot expiring January 14. Readiness falls from **140 to 133**. Weather prompts an inspection. Only the operator chooses the hold. **Download decision JSON** saves the assumptions, tool arguments, order IDs and four-day outlook. **Reset plan** returns to stock alone. Expand **What if the first truck slips?** to compare one, two and three days of delay.

**Final minute · Verify SCO.**

1. **Native SCO dashboard.** [View DeepSee](https://sco-mcp.developer.iris-cloud.app/rush/deepsee.png). **Monday blocked** points to Cocoa Ridge Chocolatiers. Its 440-pack shipment was due December 9. North Pole Confections has the lowest historical on-time rate (55.6%). The two panels answer different questions.
2. **Live weather.** [Compare the forecasts](https://sco-mcp.developer.iris-cloud.app/rush/?live=true) under **Warehouse humidity**. The simulation peaks at **89% on December 14**. Open-Meteo shows seven daily outdoor humidity peaks for Harrisburg, PA, starting today. Its values change while the snapshot keeps its three alerts.
3. **SCO Data Integration.** [Inspect the humidity response](https://sco-mcp.developer.iris-cloud.app/rush/api/humidity_risk). Under `integration`, follow seven readings through `Rush.MapForecast` into `SC.Data.RushForecast`. The `RushHumidDays` KPI counts days **above** 75%. December 12 is exactly 75%, so it stays normal.
4. **MCP.** Connect a Streamable HTTP client to `https://sco-mcp.developer.iris-cloud.app/rush/mcp` and ask “How many more orders can I fill with 20 extra packs by Monday?” Expect **10**. [Compare REST](https://sco-mcp.developer.iris-cloud.app/rush/api/simulate_replenishment?extra_packs=20) or [run the MCP command](https://github.com/Xuefeng-Zhu/sco-mcp#try-mcp-with-curl).

**Try an inspection.** On the [public dashboard](https://sco-mcp.developer.iris-cloud.app/rush/#alerts), choose **Simulate inspection** for December 14. Open issues fall from three to two while high-humidity days stay at three. **Reset simulation** restores the list. Only this tab changes. For a real SCO closure, run `./setup.sh` from [GitHub main](https://github.com/Xuefeng-Zhu/sco-mcp#clean-install) and [record the inspection](https://github.com/Xuefeng-Zhu/sco-mcp#native-deepsee-dashboard-and-inspections).

[Try the API](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) · [Tableau supplier report](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOMCPSamsMondaySupplierCallList/Dashboard1) · [Clean install](#clean-install) · [Bonus Table](#bonus-table)

### Try MCP with curl

Call one of the nine read-only tools. Look for `additional_ready` (10), `blocked` (13) and `unlocked` (the affected orders) in `result.structuredContent`.

```sh
curl -fsS https://sco-mcp.developer.iris-cloud.app/rush/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"simulate_replenishment","arguments":{"extra_packs":20,"basis":"committed"}}}'
```

For a lot check, [look up PART004 at LOC-WARE-001](https://sco-mcp.developer.iris-cloud.app/rush/api/next_lot?product=PART004&location=LOC-WARE-001). The January 1 lot has exactly 21 days left on December 11. Sam can ship the 93 units expiring January 4.

> **Sam** Who delivers late most often?  
> **Assistant** North Pole Confections has the lowest on-time rate, 169 of 304 receipts (55.6%).  
> **Sam** When should I check dry storage?  
> **Assistant** December 13–15. Relative humidity peaks at 89% on the 14th. SCO has an open Issue for each day.

[Native DeepSee dashboard](#native-deepsee-dashboard-and-inspections) · [SDK transcript](docs/mcp.txt) · [Verification report](STATUS.md)

## Monday Rescue Plan

The [planner](src/rescue.py) simulates which orders Sam can pack at `LOC-WARE-001` by the Monday after the snapshot. Each pack contains 12 candy canes (`PART001`). Try the [committed](https://sco-mcp.developer.iris-cloud.app/rush/api/simulate_replenishment?extra_packs=50) and [requested](https://sco-mcp.developer.iris-cloud.app/rush/api/simulate_replenishment?extra_packs=50&basis=requested) dates with 50 extra packs.

| Ship by December 14 | Orders | Packs needed | Blocked now | +20 | +50 | +63 |
|---|---:|---:|---:|---:|---:|---:|
| Committed by CrunchCo | 140 | 120 | 23 | 13 | 0 | 0 |
| Requested by customers | 149 | 133 | 29 | 18 | 6 | 0 |

1. Subtract shipped quantities per sales order line. Expand the remaining open and partially shipped baskets using the single-level bill of materials.
2. Count positive stock with more than 21 days of shelf life on Monday, excluding any selected hold. By default, process orders by ship date, then order ID. Reserve components in memory only for complete orders. A skipped order consumes nothing. Its shortage reflects stock at its turn.
3. Compare each undelivered candy cane shipment due by Monday against the same starting stock. Rank by extra whole orders ready, then earliest commitment and shipment ID. Show one shipment per supplier. Several alternatives cover the same orders, so their benefits cannot be added.

Sam should confirm whether at least 50 usable packs can arrive from Cocoa Ridge by Monday. The simulation assumes additional packs pass inspection and are available before packing. It excludes unconfirmed receipts, transport time and labor limits. It never places a purchase order, changes inventory or promises delivery. [Independent CSV checks](tests/test_rescue.py) verify all eight scenarios.

### Find the first quantity that works

The [planner](src/rescue.py) evaluates all 51 whole quantities from 0 through 50 against the same inventory and Monday order list. The browser requests the [three curves over REST](https://sco-mcp.developer.iris-cloud.app/rush/api/simulate_replenishment?curve=1) with `GET /rush/api/simulate_replenishment?curve=1`. The default API response and the nine public MCP tools retain their existing payloads. A different date basis or inspection hold loads a new curve.

- Click a point or focus the chart and use the arrow keys. The selected rule determines the order list. Each step marked below the chart shows who now waits compared with **one fewer pack**. At +6, CUST005 and CUST008 each lose one ready order while one different order becomes ready.
- Set an order target. Each button scans from zero for the first qualifying quantity. A later quantity can produce fewer complete orders. **Out of range** means no quantity through 50 meets the target with these settings.
- Compare rules at the **same quantity**. At +20, Max protected adds four orders and defers two relative to Date & ID. Review the customer IDs and ship dates before changing the plan. The export captures the chosen single scenario.

### Allocation, holds and shipment delays

| Rule | Stock already sufficient for an order | How the remaining orders compete | +6 ready |
|---|---|---|---:|
| Date & ID (`priority`, default) | Recalculate the whole queue | Ship date then ID | 119 |
| Small by date (`same_day`) | Keep every stock-only allocation | Ship date, candy packs needed, ID | 121 |
| Max protected (`most_orders`) | Keep every stock-only allocation | Maximize the number of complete orders across dates | 122 |

The protected rules start from Date & ID with the same hold and zero added packs. With only candy constrained, the maximum follows from taking the smallest remaining requirements first. When multiple parts are scarce, dynamic programming retains the best order set for each combination of quantities used. Equal counts favor the earlier queue positions (candy needs, date, ID). This exact search targets the small contest dataset. Its cost grows with the number of scarce components and quantities. Preserving promises can cost capacity. At +50 with the 50-pack hold, both protected rules keep 129 orders ready. Date & ID reaches 133 by displacing three previously ready orders.

[Compare +20 via REST](https://sco-mcp.developer.iris-cloud.app/rush/api/simulate_replenishment?extra_packs=20&strategy=most_orders). The `comparison` lists gains and displacements against Date & ID with the same stock. The `unlocked` and `newly_blocked` lists compare with stock alone. To test a hold, pass a full ID from `eligible_lots` as `hold_lot`. The hold excludes one eligible PART004 lot in memory. The response compares it with the same delivery and rule without a hold. A forecast never removes stock. A downloaded receipt includes order IDs, so keep it with the dispatch team.

**Carrier context.** Cocoa Ridge's last reported position is 55.5 km from the warehouse in a straight line. At the snapshot it is two days overdue with 67% historical on-time delivery. These facts inform the call. They neither predict an ETA nor change the ranking. The first call and delay estimates compare a full shipment with zero extra packs, independently of the selected replenishment.

**Four-day outlook.** Each day is an independent stress test of all remaining orders through that date, with shelf life checked again that day. The selected packs count once per scenario. No other deliveries are assumed. Without replenishment, Thursday needs 89 more candy packs and 15 gingerbread packs. A truck slipping from Monday to Thursday would leave 23, 28 and 32 fewer orders ready on the first three days. That adds up to 83 order-days of delay. An order can appear on several days.

![CrunchCo warehouse dispatch with Monday order readiness, first supplier call and humidity inspection](docs/dashboard.jpg)

## Native DeepSee dashboard and inspections

For the native dashboard and persistent inspections, use the [clean install](#clean-install) below. The public demo offers a [screenshot of the native viewer](src/deepsee.png) and keeps all nine live tools read-only.

1. Open [Warehouse dispatch](http://localhost:52773/rush/). Select **Open the native DeepSee dashboard** at the bottom. Log in to [Rush/Dispatch](http://localhost:52773/csp/sc/_DeepSee.UserPortal.DashboardViewer.zen?DASHBOARD=Rush/Dispatch.dashboard) with the local starter account `superuser` / `SYS` if prompted.
2. **Warehouse checks** shows 23 blocked orders, a 50-pack shortage and the first supplier to call. Of the 89 orders past committed delivery, 78 have shipped in full. Track those deliveries and finish the remaining 11 (9 partial and 2 unshipped).
3. Back in Warehouse dispatch, find the December 14 alert (89%). Choose **Record inspection**, enter a note describing your inspection and select **Close issue**. This changes local SCO data. Run the fresh-snapshot tests first if you want the original three alerts.
4. Reload DeepSee. **Open alerts** falls to two. **High humidity** stays at three because completing an inspection leaves the forecast intact. SCO stores the signed-in user, time and note on the closed Issue.

The [native dashboard](src/Rush/Dispatch.cls) loads in the SC namespace when IPM compiles the package. Its [supplier table](src/Rush/SupplierKPI.cls) reads the `RushOnTime` Business KPI from the `RushDelivery` cube. [Warehouse checks](src/Rush/ShiftKPI.cls) reads `RushHumidDays` from `RushWeather` alongside stock, order and Issue counts. Local setup enables the viewer on the password-protected `/csp/sc` application. The public deployment leaves the portal settings unchanged.

## Clean install

1. Use an x86-64 Linux Docker host with Compose v2, Bash, Git, curl, sha256sum or shasum, and internet access. Tested with 4 vCPUs and 16 GB RAM. Allow space for the SCO image and durable database. Ports 52773 and 8000 on loopback must be free. Python 3.9+ on the host is only needed for the API tests. Install `openapi-spec-validator` in the test environment for full schema validation in addition to the built-in contract checks.
2. Clone the repository and run setup.

   ```sh
   git clone https://github.com/Xuefeng-Zhu/sco-mcp.git holiday-rush
   cd holiday-rush
   ./setup.sh
   ```

   Linux users need Docker access and sudo for changing ownership of `.runtime/external` to 51773:51773. If Docker requires root, run `sudo ./setup.sh` and prefix subsequent Docker commands with sudo. Use a Linux filesystem under WSL2. Apple Silicon and native ARM are unverified. Prefer a remote x86-64 host with SSH port forwarding for both ports.

3. Wait for setup to print both URLs. It fetches the [organizer data](https://github.com/isc-chlangle/sc-developer-contest-setup/tree/90f15b90705043aab2cd79092db925acc3604a62/dataset) and [gateway configuration](https://github.com/intersystems-community/sco-community-setup-example/tree/6e0119435e209739f59cb325ce68c5f5433b1f76) into ignored directories. It starts SCO Community 2026.1-1.7.3, unexpires the demo accounts, installs checksum-pinned IPM 0.10.11, loads the package in SC, imports 17 CSVs once, builds analytics and adds a poller to the running production.
4. Open the dashboard using the trailing slash. Try a read through each interface.

   ```sh
   curl -u superuser:SYS 'http://localhost:52773/rush/api/next_lot?product=PART004&location=LOC-WARE-001'
   docker compose exec -T mcp python check.py
   docker compose exec -T mcp python check.py --stdio
   python3 tests/test_api.py
   ```

5. Stop with `docker compose down`. Resume the simulation with `docker compose up -d`. See [Open-Meteo](#open-meteo) for live mode. Durable data stays in `.runtime`. Rerun `./setup.sh` to reinstall code and rebuild the snapshot cubes. For a completely independent dataset use a new clone after stopping the previous stack.

**Local demo only.** The gateway uses the starter credentials. MCP HTTP has no login and is read-only by default. Keep both ports private. For a hosted demo use a private tunnel or authenticated TLS proxy, a dedicated least-privilege account and a matching MCP host/origin allowlist. Do not expose the management portal or demo credentials. Nothing is deployed by setup beyond the local Docker host.

## Online demo (InterSystems Developer Cloud)

[Find the next lot for PART004](https://sco-mcp.developer.iris-cloud.app/rush/api/next_lot?product=PART004&location=LOC-WARE-001) without signing in. The December 11 snapshot returns 93 units expiring January 4, 2027.

[Ask four preset questions](https://sco-mcp.developer.iris-cloud.app/rush/#ask) in a browser. To try all nine read-only tools, connect an MCP client using Streamable HTTP to `https://sco-mcp.developer.iris-cloud.app/rush/mcp`. The [OpenAPI document](https://sco-mcp.developer.iris-cloud.app/rush/api/openapi.json) is generated from the installed REST routes. The local specification includes Basic authentication, Issue creation and inspection closure. On Developer Cloud, reads work without credentials. Both `POST /rush/api/create_issue` and `POST /rush/api/close_issue` return 403 and are absent from public OpenAPI and MCP discovery.

The root [`Dockerfile`](Dockerfile) builds one self-contained SCO image for [Developer Cloud](https://cloud.sandbox.developer.intersystems.com/). At build time it installs the IPM module in SC, imports the pinned organizer CSVs, builds the cubes and installs the [SCO Data Integration pipeline](#humidity-data-integration). The humidity series is computed in-process (`WEATHER_URL=builtin`), so there is no weather container. Local Docker Compose setup above does not use this file.

| Developer Cloud setting | Value |
| --- | --- |
| Repository / branch | `Xuefeng-Zhu/sco-mcp` / `devcloud` |
| IRIS init method | `SC:##class(Rush.DevCloud).Init()` |
| Port | default (52773, bundled web server) |
| Memory | 2 GB |
| Variables | None required. Optional overrides include `RUSH_ADMIN_PASSWORD`, `SNAPSHOT_DATE` and `HUMIDITY_THRESHOLD`. |

The image replaces the starter account passwords with random values at build time. To check it locally, run `docker compose -f devcloud/compose.yaml up --build -d` and follow the init instructions in [devcloud/compose.yaml](devcloud/compose.yaml). Run the login checks in `tests/test_api.py` against the local [Compose stack](compose.yaml) only.

## Client configuration

Connect locally over Streamable HTTP at `http://127.0.0.1:8000/mcp` or use the hosted endpoint in the [judge guide](#three-minute-guide-for-judges).

For local clients, use the absolute clone path. The stdio examples launch the server inside the running container with no host Python dependencies. Docker must be on the desktop client's PATH. Replace `/absolute/holiday-rush` in the example.

**Claude Desktop** in `claude_desktop_config.json`

```json
{
  "mcpServers": {
    "sco": {
      "command": "docker",
      "args": ["compose", "-f", "/absolute/holiday-rush/compose.yaml", "exec", "-T", "mcp", "python", "server.py"]
    }
  }
}
```

**Codex** in `~/.codex/config.toml`

```toml
[mcp_servers.sco]
url = "http://127.0.0.1:8000/mcp"
```

**Cursor** in `.cursor/mcp.json`

```json
{"mcpServers":{"sco":{"url":"http://127.0.0.1:8000/mcp"}}}
```

Reload the client and check the tool list. For a local Python environment install `mcp_server/requirements.txt` and run `python mcp_server/server.py` for stdio. Set `SCO_URL`, `SCO_USER` and `SCO_PASSWORD` to change the connection. The Compose service connects internally to `http://gateway/rush`.

**Writes** are opt-in. Add `-e READ_ONLY=false` after `exec -T` in the stdio command for one client, or run `READ_ONLY=false docker compose up -d mcp` to enable writes for the service too. Revert with `READ_ONLY=true docker compose up -d mcp`. Require user confirmation in the client. Each call creates a distinct Issue. Read-only mode controls the MCP surface only. Authenticated REST users can still POST.

## Tools and definitions

Each of the nine read tools maps directly to `GET /rush/api/{name}`. The Python adapter only handles transport. [Rush.API](src/Rush/API.cls) calls [Rush.Service](src/Rush/Service.cls) for the same results used in the page.

| Tool | Meaning |
|---|---|
| `do_this_first` | Up to three actions. Confirm the highest-impact shipment for committed orders, review the earliest lot expiring today through day 21, check peak humidity above threshold, then follow up the oldest late order. |
| `simulate_replenishment` | [Monday Rescue Plan](#monday-rescue-plan). Optional `extra_packs` (integer 0–99999, default 0), `basis` (`committed` or `requested`), `strategy` (`priority`, `same_day`, `most_orders`) and `hold_lot` (eligible gingerbread ID). Returns order changes, shortages, supplier context and delay scenarios. |
| `supplier_on_time` | Worst first. One fact per supply shipment. A matching supplier and PO must exist via a shipment line. Only receipts through the snapshot with a commitment count. Arrival at or before committed arrival is on time. |
| `next_lot` | Required `product`, optional `location` and `today` (YYYY-MM-DD). Positive quantity, known expiry strictly after calendar day 21. Sort by expiry timestamp then unique inventory uid. No match gives HTTP 200 with `lot: null`. |
| `expiring_inventory` | Units expiring from today through day 21 inclusive divided by all positive units. Expired units shown separately. |
| `late_sales_orders` | Non-closed orders past committed delivery, split by fulfillment status, plus the five oldest. |
| `revenue_by_product` | Sum USD line values on closed orders in the snapshot. |
| `humidity_risk` | Seven forecast days, SCO high-day counts and [21 days of indoor peaks](docs/humidity-history.md) ranked by zone. Set `live: true` to add [Open-Meteo](#open-meteo) outdoor peaks. |
| `list_issues` | Open SCO Issues, newest first. |
| `create_issue` **WRITE** | POST JSON such as `{"location":"LOC-WARE-001","description":"Inspect packaging"}`. Returns the new SCO uid. |

Open [`/rush/api/docs`](http://localhost:52773/rush/api/docs) from **API docs** on the dashboard. Expand `GET /next_lot`, select **Try it out**, then **Execute** with the example values. Swagger UI 5.32.0 ships locally and uses the browser’s Basic login. [`/rush/api/openapi.json`](http://localhost:52773/rush/api/openapi.json) lists each MCP tool name as its operation ID. Both local POST operations change SCO data. The dashboard submits `POST /rush/api/close_issue` with JSON fields `id` and `note` (1–512 characters). Only open humidity Issues from RushWeather can be closed. This action is available through authenticated REST and stays outside MCP, even when MCP creation is enabled.

Set `SNAPSHOT_DATE=2026-12-11` and `HUMIDITY_THRESHOLD=75` in a local `.env` to customize defaults, then rerun setup. The date changes the operational cutoff, receipt filter and simulated forecast window. Live weather always starts on the current Harrisburg date. Inventory balances and closed-order statuses remain the original snapshot. Historical Issues persist. The request-level date override only affects the lot lookup.

### Automatic interactive API documentation

[Open the live documentation](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) to check the lot decision with two different ship dates. The [Rush.AutoDocs base class](src/Rush/AutoDocs.cls) discovers routes and typed parameters from the installed IRIS dictionary on every schema request. Recompiling a dispatch class changes the next response. The [reproduction guide](docs/automatic-api-docs.md) includes a second example that inherits the docs page with no explicit docs routes.

### Verify the SCO components with IPM

The [community registry](https://pm.community.intersystems.com/packages/sco-mcp) and this checkout both provide version 1.2.1 with the optional curve query. Try the chart and target search in the [hosted 1.2.1 demo](https://sco-mcp.developer.iris-cloud.app/rush/#rescue) or run the full checkout locally.

[The module](module.xml) installs the Rush classes and registers `/rush` in the **SC** namespace. Use a disposable SCO Community 1.7.3 instance with IPM enabled in SC. The full setup includes the native dashboard, inspection workflow, forecast pipeline, Open-Meteo option and Monday Rescue Plan. An IPM-only install does not provision the dataset or start the web stack. For a working dashboard, run `./setup.sh` from a clean clone. It mounts the Python helpers, Swagger assets and CSV under `/rush/src`, imports the contest data and starts the gateway and weather service.

Local setup loads the checkout with `zpm "load /rush"`. Skip registry installation there. On a separate fresh instance, open an IRIS terminal in **SC** and run `zpm "repo -list"`. If the community registry is missing, add it once with the first command below. The search should find [sco-mcp 1.2.1](https://pm.community.intersystems.com/packages/sco-mcp/). If it does not, check HTTPS connectivity from IRIS and confirm that the repository is enabled in SC.

```objectscript
zpm "repo -n community -remote -url https://pm.community.intersystems.com/ -publish 0"
zpm "search sco-mcp"
zpm "install sco-mcp"
zpm "list"
write ##class(%Dictionary.ClassDefinition).%ExistsId("Rush.API"),!
write ##class(%Dictionary.ClassDefinition).%ExistsId("Rush.AutoDocs"),!
```

Look for `sco-mcp` version `1.2.1` and a result of `1` for both class checks. With the full stack running, open **API docs** and run `GET /next_lot` for `PART004` at `LOC-WARE-001`. On the December 11 snapshot, Sam should pick 93 units expiring January 4, 2027.

### Open-Meteo

**Compare weather without changing the demo.** Open [Warehouse dispatch](https://sco-mcp.developer.iris-cloud.app/rush/?live=true) and look under **Warehouse humidity**. **Compare live forecast** shows seven outdoor daily peaks alongside the simulated week. The three snapshot alerts, the KPI and the inspection history stay unchanged. A normal page load makes no Open-Meteo request.

- [REST with live comparison](https://sco-mcp.developer.iris-cloud.app/rush/api/humidity_risk?live=true) and MCP `humidity_risk` with `{"live":true}` return the extra `live` object. Check `live.status` before reading `live.forecast`. If the provider is unavailable, the comparison omits readings and reports `unavailable`.
- The [forecast client](src/forecast_feed.py) requests `relative_humidity_2m_max` at the Harrisburg warehouse coordinates stored in SCO. Seven dates start today in `America/New_York`. Outdoor relative humidity at two meters is a reason to inspect storage. Indoor conditions still need to be checked on site.
- The server shares one validated week across clients for up to 30 minutes, refreshes at the local date change and waits one minute after a failed request. Weather data from [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Rush labels days above the configured limit and counts them. The [free API](https://open-meteo.com/en/terms) is for non-commercial use.

**Drive local SCO alerts with live weather.** From the GitHub checkout, choose one setup command at a time.

```sh
./setup.sh --live
# To return to the original simulation and its inspection records
./setup.sh
```

The [live Compose override](compose.live.yaml) stores its own database in `.runtime/external-live`. To resume it after stopping, run `docker compose -f compose.yaml -f compose.live.yaml up -d`. The live warehouse forecast goes through the [same SCO pipeline](#humidity-data-integration), so the KPI, priority list and new Issues reflect current outdoor peaks. The inventory, orders and synthetic indoor history remain on the contest snapshot. Open Issues persist until inspected.

Live setup requires a successful forecast load. On a later outage, the production keeps the last committed week. The dashboard shows its fetch time and flags readings older than 32 minutes. The simulation uses `.runtime/external` and works independently of Open-Meteo.

### Humidity data integration

**Task 3 uses SCO Data Integration, a Business KPI and SCO Issues.** Open the [live humidity response](https://sco-mcp.developer.iris-cloud.app/rush/api/humidity_risk) and look for `integration`. It identifies the target model, the transform, the seven readings and the UTC time the forecast last changed.

1. By default [Rush.Weather](src/Rush/Weather.cls) polls the [external mock](weather/server.py) every 60 seconds. The [source check](src/forecast_feed.py) requires one reading per warehouse per day for the full week. Developer Cloud generates the same input in its single container. Both modes send a typed [forecast batch](src/Rush/ForecastBatch.cls) to the same queued operation.
2. [Rush.LoadForecast](src/Rush/LoadForecast.cls) runs the [DTL mapping](src/Rush/MapForecast.cls) for each reading. The target is [SC.Data.RushForecast](src/SC/Data/RushForecast.cls), a custom SCO object keyed by warehouse and date. At the default threshold, 75% is normal and 76% is high.
3. The operation commits the forecast and new `SC_Data.Issue` rows in one transaction. A failed write leaves the previous week intact. An open Issue suppresses duplicates. After an inspection, a higher reading above the limit or a return to high risk can trigger a new Issue.
4. Changed forecasts rebuild the `RushWeather` cube. The `RushHumidDays` KPI counts three high days on December 13–15. Closing an Issue changes the open count while the KPI still shows three.

**Inspect the pipeline locally.** Setup uses the SCO production utility to install both hosts under **Data Integration** in `SC.Core.BP.SCDefaultProduction`. This is a code-defined integration and requires no manual Workbench steps. In the SC namespace, open the production Message Viewer and trace a `Rush.ForecastBatch` from `Rush.Weather` to `Rush.LoadForecast`. Check the [model and message queries](STATUS.md#forecast-pipeline) or inspect the registered model directly.

```sh
curl -u superuser:SYS http://localhost:52773/api/SC/scmodel/v1/objects/RushForecast
```

### Inside SCO

- [Import](src/Rush/Import.cls) maps external IDs to uid and uses prepared SQL in Embedded Python. The inventory uid doubles as the lot number. The product ImageUrl column contains currency codes and SalesOrder has no Type field, so these two inputs are skipped.
- [RushDelivery](src/Rush/DeliveryCube.cls) and [RushWeather](src/Rush/WeatherCube.cls) are DeepSee cubes. [Analytics](src/Rush/Analytics.cls) registers active SCO Business KPIs `RushOnTime` and `RushHumidDays`. The service uses SCO's KPI implementation and computes one decimal from its raw and base counts. To check native output run `curl -u superuser:SYS 'http://localhost:52773/api/sc/scbi/v1/kpi/values/RushOnTime?expandDimension=supplier'`.
- To reload the IPM package manually after bootstrap, run `docker compose exec sco iris session IRIS -U SC`, then `zpm "load /rush"` and `do $system.Status.DisplayError(##class(Rush.Install).Run())`. The local module installs classes and the web application. The snapshot, static page, weather and gateway depend on the Compose mounts and services.
- For startup problems check `docker compose ps`, `docker compose logs --tail 50 sco gateway weather mcp`, the SC production Event Log and `.runtime/{ipm,install,data}.log`. The first image pull can take several minutes. Use `./setup.sh` again after fixing connectivity or permissions.

## Bonus Table

[Contest scoring](https://community.intersystems.com/post/technology-bonuses-intersystems-programming-contest-holiday-rush-supply-chain)

| Bonus Title | Proof | Added |
|---|---|---|
| Build Your Own Dataset | [63 synthetic indoor readings](src/data/warehouse-humidity.csv) add daily `peak_rh` by warehouse and zone. [Rank inspections](docs/humidity-history.md) over 21 days. Receiving leads with 8 breaches, ahead of dry storage (5) and packing (1). [Live results](https://sco-mcp.developer.iris-cloud.app/rush/api/humidity_risk) · [Separate forecast](weather/server.py) | +3 |
| Embedded Python | [Transactional import](src/Rush/Import.cls), [weather ingestion](src/Rush/Weather.cls) and [shared queries](src/Rush/Service.cls) | +3 |
| Docker Container Usage | [Clean install and verification](#clean-install) with four services in [compose.yaml](compose.yaml) | +2 |
| IPM Package Deployment | [sco-mcp 1.2.1 on the community registry](https://pm.community.intersystems.com/packages/sco-mcp/) · [Open Exchange](https://openexchange.intersystems.com/package/SCO-MCP) · [Installation and verification](#verify-the-sco-components-with-ipm) · [module.xml](module.xml) | +2 |
| Implement an InterSystems Community Idea — [DPI-I-767](https://ideas.intersystems.com/ideas/DPI-I-767) (Community Opportunity) | [Rush.AutoDocs](src/Rush/AutoDocs.cls) generates [OpenAPI](https://sco-mcp.developer.iris-cloud.app/rush/api/openapi.json) from installed routes and method metadata. Sam can test the 21-day cutoff in [Swagger UI](https://sco-mcp.developer.iris-cloud.app/rush/api/docs). [Reproduce a route change](docs/automatic-api-docs.md) · [Tests](tests/test_autodocs.py) · [Independent library API check](tests/library_docs.py) | +4 |
| Find a Bug in Supply Chain Orchestrator | [#91 Scenario Analysis API: PATCH returns 404 for a template without validation](https://github.com/intersystems-community/sco-bug-reports/issues/91), [#92 Deleting a validation rule leaves a stale template mapping that PATCH rejects](https://github.com/intersystems-community/sco-bug-reports/issues/92), [#93 Transformation rule PUT rejects the empty preprocessor returned by GET](https://github.com/intersystems-community/sco-bug-reports/issues/93). The contest caps bug points at 3, subject to review. | +3 |
| Online Demo | [Warehouse dispatch on InterSystems Developer Cloud](https://sco-mcp.developer.iris-cloud.app/rush/) · [Interactive API docs](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) · [MCP connection instructions](#online-demo-intersystems-developer-cloud) | +2 |
| First Article on Developer Community | [Which Lot Ships Today? Teaching an AI Agent to Read InterSystems Supply Chain Orchestrator](https://community.intersystems.com/post/which-lot-ships-today-teaching-ai-agent-read-intersystems-supply-chain-orchestrator) | +2 |
| Second Article on Developer Community | [Chinese translation: 今天该发哪一批货？教 AI Agent 读懂 InterSystems Supply Chain Orchestrator](https://cn.community.intersystems.com/post/%E4%BB%8A%E5%A4%A9%E8%AF%A5%E5%8F%91%E5%93%AA%E4%B8%80%E6%89%B9%E8%B4%A7%EF%BC%9F%E6%95%99-ai-agent-%E8%AF%BB%E6%87%82-intersystems-supply-chain-orchestrator) | +1 |
| Business Intelligence Visualization (Tableau) | [Tableau Public report: Sam's Monday supplier call list](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOMCPSamsMondaySupplierCallList/Dashboard1) (click a supplier to filter its late shipments and call list), built on the `Rush_BI` views via the [extract](bi/data/sam-monday.xlsx); [connection guide](bi/README.md) | +3 |
| Video | [SCO MCP · Can Sam Ship All 140 Orders on Monday? (YouTube, 4:30)](https://youtu.be/BZcoOkhq_qc) | +3 |
| Complete the Survey | Completed on 2026-12-16 ([SCO contest questionnaire](https://forms.cloud.microsoft/r/AGuRKF5Jpn)) | +1 |
