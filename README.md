# SCO MCP • Holiday Rush

**TL;DR** Run `./setup.sh` in a clean clone with Docker Compose v2. Open [Warehouse dispatch](http://localhost:52773/rush/) with `superuser` / `SYS`, or connect an MCP client to `http://127.0.0.1:8000/mcp`. Ask **“Which lot of PART004 can I ship today, and which supplier needs a call?”**

One set of IRIS services drives the dashboard, authenticated REST API and seven read tools. An optional eighth tool opens an SCO Issue. The warehouse clock starts on December 11, 2026.

> **Sam** Which lot should I pick for PART004 at LOC-WARE-001?  
> **Assistant** Pick 93 units from lot `7c6c1fec-05e8-4c04-864c-c1be8d6d942e`. It expires January 4. The January 1 lot has exactly 21 days left and misses the cutoff.  
> **Sam** Who delivers late most often?  
> **Assistant** North Pole Confections has the lowest on-time rate, 169 of 304 receipts (55.6%).  
> **Sam** When should I check dry storage?  
> **Assistant** December 13–15. Relative humidity peaks at 89% on the 14th. SCO has an open Issue for each day.

[SDK transcript](docs/mcp.txt) · [Verification report](STATUS.md)

![CrunchCo warehouse dispatch with lot picker, supplier comparisons, sales and humidity](docs/dashboard.jpg)

## Clean install

1. Use an x86-64 Linux Docker host with Compose v2, Bash, Git, curl, sha256sum or shasum, and internet access. Tested with 4 vCPUs and 16 GB RAM. Allow space for the SCO image and durable database. Ports 52773 and 8000 on loopback must be free. Python 3.9+ on the host is only needed for the API tests.
2. Clone this local repository. For example, from its parent directory run the following.

   ```sh
   git clone ./app holiday-rush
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

## Client configuration

Use the absolute clone path. The stdio examples launch the server inside the running container with no host Python dependencies. Docker must be on the desktop client's PATH. Replace `/absolute/holiday-rush` in the example.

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

Each read name maps directly to `GET /rush/api/{name}`. The Python adapter only handles transport. [Rush.API](src/Rush/API.cls) calls [Rush.Service](src/Rush/Service.cls) for the same results used in the page.

| Tool | Meaning |
|---|---|
| `supplier_on_time` | Worst first. One fact per supply shipment. A matching supplier and PO must exist via a shipment line. Only receipts through the snapshot with a commitment count. Arrival at or before committed arrival is on time. |
| `next_lot` | Required `product`, optional `location` and `today` (YYYY-MM-DD). Positive quantity, known expiry strictly after calendar day 21. Sort by expiry timestamp then unique inventory uid. No match gives HTTP 200 with `lot: null`. |
| `expiring_inventory` | Units expiring from today through day 21 inclusive divided by all positive units. Expired units shown separately. |
| `late_sales_orders` | Non-closed orders past committed delivery day, plus five oldest. |
| `revenue_by_product` | Sum USD line values on closed orders in the snapshot. |
| `humidity_risk` | Seven daily readings per warehouse and SCO high-day counts. |
| `list_issues` | Open SCO Issues, newest first. |
| `create_issue` **WRITE** | POST JSON such as `{"location":"LOC-WARE-001","description":"Inspect packaging"}`. Returns the new SCO uid. |

Set `SNAPSHOT_DATE=2026-12-11` and `HUMIDITY_THRESHOLD=75` in a local `.env` to customize defaults, then rerun setup. The date changes the operational cutoff, receipt filter and forecast window. Inventory balances and closed-order statuses remain the original snapshot. Historical Issues persist. The request-level date override only affects the lot lookup.

### Inside SCO

- [Import](src/Rush/Import.cls) maps external IDs to uid and uses prepared SQL in Embedded Python. The inventory uid doubles as the lot number. The product ImageUrl column contains currency codes and SalesOrder has no Type field, so these two inputs are skipped.
- [RushDelivery](src/Rush/DeliveryCube.cls) and [RushWeather](src/Rush/WeatherCube.cls) are DeepSee cubes. [Analytics](src/Rush/Analytics.cls) registers active SCO Business KPIs `RushOnTime` and `RushHumidDays`. The service uses SCO's KPI implementation and computes one decimal from its raw and base counts. To check native output run `curl -u superuser:SYS 'http://localhost:52773/api/sc/scbi/v1/kpi/values/RushOnTime?expandDimension=supplier'`.
- [Rush.Weather](src/Rush/Weather.cls) is a single-worker Interoperability service in `SC.Core.BP.SCDefaultProduction`. Every 60 seconds it calls the [external mock](weather/server.py), saves changed forecasts transactionally and refreshes the weather cube on change. Above the threshold it inserts an externalEvent Issue unless the same warehouse/day already has an active RushWeather Issue. Closing an alert while the risk persists allows a new one on the next poll.
- To reload the IPM package manually after bootstrap, run `docker compose exec sco iris session IRIS -U SC`, then `zpm "load /rush"` and `do $system.Status.DisplayError(##class(Rush.Install).Run())`. The local module installs classes and the web application. The snapshot, static page, weather and gateway depend on the Compose mounts and services.
- For startup problems check `docker compose ps`, `docker compose logs --tail 50 sco gateway weather mcp`, the SC production Event Log and `.runtime/{ipm,install,data}.log`. The first image pull can take several minutes. Use `./setup.sh` again after fixing connectivity or permissions.

## Bonus Table

| Item | Evidence |
|---|---|
| Docker | Four services in [compose.yaml](compose.yaml) |
| IPM | [module.xml](module.xml), installed locally with zpm |
| Embedded Python | Transactional import, weather ingestion and shared queries |
| Own data | Deterministic external seven-day humidity series with an exact-threshold day and three-day spell |
| Online demo preparation | Loopback stack, private tunnel instructions, read-only MCP and screenshot. No public instance |
| Article | TODO |
| Video | TODO |
| Survey | TODO |
