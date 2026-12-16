# SCO MCP · Holiday Rush

## TL;DR

SCO MCP helps Sam pick the next shippable lot, call late suppliers, and act on humidity alerts using InterSystems Supply Chain Orchestrator. [Open the read-only dashboard](https://sco-mcp.developer.iris-cloud.app/rush/) without signing in or [watch the three-minute walkthrough](https://youtu.be/kRwZiHrUXfs). For a local install, run `./setup.sh` from a clean clone on x86-64 Linux with Docker Compose v2.

[Try the API](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) · [Tableau supplier report](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOMCPSamsMondaySupplierCallList/Dashboard1) · [Clean install](#clean-install) · [Bonus Table](#bonus-table)

**Local setup.** Open [Warehouse dispatch](http://localhost:52773/rush/) with `superuser` / `SYS`, or connect an MCP client to `http://127.0.0.1:8000/mcp`. Ask **“Which lot of PART004 can I ship today, and which supplier needs a call?”**

## Sam's morning shift in 3 minutes

1. Open Warehouse dispatch and check the snapshot date and late order count.
2. Read **Do this first** and review the 410 units of PART010 expiring December 12.
3. Enter `PART004` and select **Find next lot**. Pick the 93 units expiring January 4.
4. Call North Pole Confections about upcoming deliveries. Only 55.6% arrived on time.
5. Check the December 14 humidity peak (89%) and match it to the open dry storage Issue. Start inspections at the receiving dock, where humidity exceeded 75% on eight of the previous 21 days.
6. Ask your MCP client “What should I do first, and which lot of PART004 can I ship?”

> **Sam** Which lot should I pick for PART004 at LOC-WARE-001?  
> **Assistant** Pick 93 units from lot `7c6c1fec-05e8-4c04-864c-c1be8d6d942e`. It expires January 4. The January 1 lot has exactly 21 days left and misses the cutoff.  
> **Sam** Who delivers late most often?  
> **Assistant** North Pole Confections has the lowest on-time rate, 169 of 304 receipts (55.6%).  
> **Sam** When should I check dry storage?  
> **Assistant** December 13–15. Relative humidity peaks at 89% on the 14th. SCO has an open Issue for each day.

[SDK transcript](docs/mcp.txt) · [Verification report](STATUS.md)

![CrunchCo warehouse dispatch with lot picker, supplier comparisons, sales and humidity](docs/dashboard.jpg)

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

5. Stop with `docker compose down`. Resume with `docker compose up -d`. Durable data stays in `.runtime`. Rerun `./setup.sh` to reinstall code and rebuild the snapshot cubes. For a completely independent dataset use a new clone after stopping the previous stack.

**Local demo only.** The gateway uses the starter credentials. MCP HTTP has no login and is read-only by default. Keep both ports private. For a hosted demo use a private tunnel or authenticated TLS proxy, a dedicated least-privilege account and a matching MCP host/origin allowlist. Do not expose the management portal or demo credentials. Nothing is deployed by setup beyond the local Docker host.

## Online demo (InterSystems Developer Cloud)

[Find the next lot for PART004](https://sco-mcp.developer.iris-cloud.app/rush/api/next_lot?product=PART004&location=LOC-WARE-001) without signing in. The December 11 snapshot returns 93 units expiring January 4, 2027.

To try the eight read-only tools, connect an MCP client using Streamable HTTP to `https://sco-mcp.developer.iris-cloud.app/rush/mcp`. The [OpenAPI document](https://sco-mcp.developer.iris-cloud.app/rush/api/openapi.json) is generated from the installed REST routes. The local specification includes Basic authentication and issue creation. On Developer Cloud, reads work without credentials and `POST /rush/api/create_issue` returns 403. The public MCP tool list omits that operation.

The root [`Dockerfile`](Dockerfile) builds one self-contained SCO image for [Developer Cloud](https://cloud.sandbox.developer.intersystems.com/). At build time it installs the IPM module in SC, imports the pinned organizer CSVs, builds the cubes and attaches the humidity poller. The humidity series is computed in-process (`WEATHER_URL=builtin`), so there is no weather container. Local Docker Compose setup above does not use this file.

| Developer Cloud setting | Value |
| --- | --- |
| Repository / branch | `Xuefeng-Zhu/sco-mcp` / `devcloud` |
| IRIS init method | `SC:##class(Rush.DevCloud).Init()` |
| Port | default (52773, bundled web server) |
| Memory | 2 GB |
| Variables | None required. Optional overrides include `RUSH_ADMIN_PASSWORD`, `SNAPSHOT_DATE` and `HUMIDITY_THRESHOLD`. |

The image replaces the starter account passwords with random values at build time. To check it locally, run `docker compose -f devcloud/compose.yaml up --build -d` and follow the init instructions in [devcloud/compose.yaml](devcloud/compose.yaml). Run the login checks in `tests/test_api.py` against the local [Compose stack](compose.yaml) only.

## Client configuration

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

Each of the eight read tools maps directly to `GET /rush/api/{name}`. The Python adapter only handles transport. [Rush.API](src/Rush/API.cls) calls [Rush.Service](src/Rush/Service.cls) for the same results used in the page.

| Tool | Meaning |
|---|---|
| `do_this_first` | Take the first three available actions in order. Review the earliest positive lot expiring today through day 21, call the least punctual supplier with delays, check the highest humidity above threshold, then follow up the oldest late order. Break ties by ID, or by day then site for humidity. |
| `supplier_on_time` | Worst first. One fact per supply shipment. A matching supplier and PO must exist via a shipment line. Only receipts through the snapshot with a commitment count. Arrival at or before committed arrival is on time. |
| `next_lot` | Required `product`, optional `location` and `today` (YYYY-MM-DD). Positive quantity, known expiry strictly after calendar day 21. Sort by expiry timestamp then unique inventory uid. No match gives HTTP 200 with `lot: null`. |
| `expiring_inventory` | Units expiring from today through day 21 inclusive divided by all positive units. Expired units shown separately. |
| `late_sales_orders` | Non-closed orders past committed delivery day, plus five oldest. |
| `revenue_by_product` | Sum USD line values on closed orders in the snapshot. |
| `humidity_risk` | Seven forecast days, SCO high-day counts and [21 days of indoor peaks](docs/humidity-history.md) ranked by zone. |
| `list_issues` | Open SCO Issues, newest first. |
| `create_issue` **WRITE** | POST JSON such as `{"location":"LOC-WARE-001","description":"Inspect packaging"}`. Returns the new SCO uid. |

Open [`/rush/api/docs`](http://localhost:52773/rush/api/docs) from **API docs** on the dashboard. Expand `GET /next_lot`, select **Try it out**, then **Execute** with the example values. Swagger UI 5.32.0 ships locally and uses the browser’s Basic login. [`/rush/api/openapi.json`](http://localhost:52773/rush/api/openapi.json) lists each MCP tool name as its operation ID. Executing the POST creates a real Issue.

Set `SNAPSHOT_DATE=2026-12-11` and `HUMIDITY_THRESHOLD=75` in a local `.env` to customize defaults, then rerun setup. The date changes the operational cutoff, receipt filter and forecast window. Inventory balances and closed-order statuses remain the original snapshot. Historical Issues persist. The request-level date override only affects the lot lookup.

### Automatic interactive API documentation

[Open the live documentation](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) to check the lot decision with two different ship dates. The [Rush.AutoDocs base class](src/Rush/AutoDocs.cls) discovers routes and typed parameters from the installed IRIS dictionary on every schema request. Recompiling a dispatch class changes the next response. The [reproduction guide](docs/automatic-api-docs.md) includes a second example that inherits the docs page with no explicit docs routes.

### Verify the SCO components with IPM

[The module](module.xml) installs the Rush classes and registers `/rush` in the **SC** namespace. Use a disposable SCO Community 1.7.3 instance with IPM enabled in SC. Version 1.1.0 includes the automatic documentation classes and zone history. For a working dashboard, run `./setup.sh` from a clean clone. It mounts the Python helpers, Swagger assets and CSV under `/rush/src`, imports the contest data and starts the gateway and weather service.

For a local checkout mounted at `/rush`, setup runs `zpm "load /rush"`. To install [sco-mcp 1.1.0 from the community registry](https://pm.community.intersystems.com/packages/sco-mcp/) on a fresh instance, run `zpm "install sco-mcp"` in SC. In the SC terminal, verify the installed module, dispatch class and documentation base class with:

```objectscript
zpm "list"
write ##class(%Dictionary.ClassDefinition).%ExistsId("Rush.API"),!
write ##class(%Dictionary.ClassDefinition).%ExistsId("Rush.AutoDocs"),!
```

Look for `sco-mcp` version `1.1.0` and a result of `1` for both class checks. With the full stack running, open **API docs** and run `GET /next_lot` for `PART004` at `LOC-WARE-001`. On the December 11 snapshot, Sam should pick 93 units expiring January 4, 2027.

### Inside SCO

- [Import](src/Rush/Import.cls) maps external IDs to uid and uses prepared SQL in Embedded Python. The inventory uid doubles as the lot number. The product ImageUrl column contains currency codes and SalesOrder has no Type field, so these two inputs are skipped.
- [RushDelivery](src/Rush/DeliveryCube.cls) and [RushWeather](src/Rush/WeatherCube.cls) are DeepSee cubes. [Analytics](src/Rush/Analytics.cls) registers active SCO Business KPIs `RushOnTime` and `RushHumidDays`. The service uses SCO's KPI implementation and computes one decimal from its raw and base counts. To check native output run `curl -u superuser:SYS 'http://localhost:52773/api/sc/scbi/v1/kpi/values/RushOnTime?expandDimension=supplier'`.
- [Rush.Weather](src/Rush/Weather.cls) is a single-worker Interoperability service in `SC.Core.BP.SCDefaultProduction`. Every 60 seconds it calls the [external mock](weather/server.py), saves changed forecasts transactionally and refreshes the weather cube on change. Above the threshold it inserts an externalEvent Issue unless the same warehouse/day already has an active RushWeather Issue. Closing an alert while the risk persists allows a new one on the next poll.
- To reload the IPM package manually after bootstrap, run `docker compose exec sco iris session IRIS -U SC`, then `zpm "load /rush"` and `do $system.Status.DisplayError(##class(Rush.Install).Run())`. The local module installs classes and the web application. The snapshot, static page, weather and gateway depend on the Compose mounts and services.
- For startup problems check `docker compose ps`, `docker compose logs --tail 50 sco gateway weather mcp`, the SC production Event Log and `.runtime/{ipm,install,data}.log`. The first image pull can take several minutes. Use `./setup.sh` again after fixing connectivity or permissions.

## Bonus Table

[Contest scoring](https://community.intersystems.com/post/technology-bonuses-intersystems-programming-contest-holiday-rush-supply-chain)

| Bonus Title | Proof | Added |
|---|---|---|
| Build Your Own Dataset | [63 synthetic zone readings](src/data/warehouse-humidity.csv) · [inspection ranking](docs/humidity-history.md) · [seven-day forecast](weather/server.py) · [live results](https://sco-mcp.developer.iris-cloud.app/rush/api/humidity_risk) | +3 |
| Embedded Python | [Transactional import](src/Rush/Import.cls), [weather ingestion](src/Rush/Weather.cls) and [shared queries](src/Rush/Service.cls) | +3 |
| Docker Container Usage | [Clean install and verification](#clean-install) with four services in [compose.yaml](compose.yaml) | +2 |
| IPM Package Deployment | [sco-mcp 1.1.0 on the community registry](https://pm.community.intersystems.com/packages/sco-mcp/) · [Open Exchange](https://openexchange.intersystems.com/package/SCO-MCP) · [Installation and verification](#verify-the-sco-components-with-ipm) · [module.xml](module.xml) | +2 |
| Implement an InterSystems Community Idea — [DPI-I-767](https://ideas.intersystems.com/ideas/DPI-I-767) (Community Opportunity) | [Rush.AutoDocs](src/Rush/AutoDocs.cls) generates [OpenAPI](https://sco-mcp.developer.iris-cloud.app/rush/api/openapi.json) from installed routes and method metadata. Sam can test the 21-day cutoff in [Swagger UI](https://sco-mcp.developer.iris-cloud.app/rush/api/docs). [Reproduce a route change](docs/automatic-api-docs.md) · [Tests](tests/test_autodocs.py) | +4 |
| Find a Bug in Supply Chain Orchestrator | [#91 Scenario Analysis API: PATCH returns 404 for a template without validation](https://github.com/intersystems-community/sco-bug-reports/issues/91), [#92 Deleting a validation rule leaves a stale template mapping that PATCH rejects](https://github.com/intersystems-community/sco-bug-reports/issues/92), [#93 Transformation rule PUT rejects the empty preprocessor returned by GET](https://github.com/intersystems-community/sco-bug-reports/issues/93). The contest caps bug points at 3, subject to review. | +3 |
| Online Demo | [Warehouse dispatch on InterSystems Developer Cloud](https://sco-mcp.developer.iris-cloud.app/rush/) · [Interactive API docs](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) · [MCP connection instructions](#online-demo-intersystems-developer-cloud) | +2 |
| First Article on Developer Community | [Which Lot Ships Today? Teaching an AI Agent to Read InterSystems Supply Chain Orchestrator](https://community.intersystems.com/post/which-lot-ships-today-teaching-ai-agent-read-intersystems-supply-chain-orchestrator) | +2 |
| Second Article on Developer Community | [Chinese translation: 今天该发哪一批货？教 AI Agent 读懂 InterSystems Supply Chain Orchestrator](https://cn.community.intersystems.com/post/%E4%BB%8A%E5%A4%A9%E8%AF%A5%E5%8F%91%E5%93%AA%E4%B8%80%E6%89%B9%E8%B4%A7%EF%BC%9F%E6%95%99-ai-agent-%E8%AF%BB%E6%87%82-intersystems-supply-chain-orchestrator) | +1 |
| Business Intelligence Visualization (Tableau) | [Tableau Public report: Sam's Monday supplier call list](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOMCPSamsMondaySupplierCallList/Dashboard1) (click a supplier to filter its late shipments and call list), built on the `Rush_BI` views via the [extract](bi/data/sam-monday.xlsx); [connection guide](bi/README.md) | +3 |
| Video | [SCO MCP: Which Lot Ships Today? A Holiday Rush Demo (YouTube, 3 min)](https://youtu.be/kRwZiHrUXfs) | +3 |
| Complete the Survey | Completed on 2026-12-16 ([SCO contest questionnaire](https://forms.cloud.microsoft/r/AGuRKF5Jpn)) | +1 |
