# Verification report

## Dispatch decisions · December 16, 2026

A clean x86-64 Sandcovery checkout of candidate `9832e00` passed setup and **35 tests without skips** on SCO Community 2026.1-1.7.3. HTTP and stdio each exercised all nine tools, including the new strategy and hold inputs. The independent IRIS documentation fixture, mobile layout, seven-day Open-Meteo comparison and authenticated inspection passed. After one local closure, DeepSee showed two open alerts and three forecast risk days.

* [Allocation tests](tests/test_rescue.py) check 119 / 121 / 122 ready with six extra packs, 129 ready with twenty under Max protected, and 133 with fifty under Date & ID when holding the first eligible 50-pack gingerbread lot. They also compare the multi-ingredient search with exhaustive enumeration at 72 capacity pairs.
* [Public image checks](tests/readonly_demo.py) passed after `Init()` and `VerifyBuild()`. Nine generated response schemas matched live responses, the three rules and joint scenario agreed across REST and MCP, and both writes returned 403.
* [Chromium](tests/rescue_browser.py) captured four real MCP exchanges, compared each with its on-page trace, verified the downloaded receipt against the hold response, exercised reset and checked isolation in a second tab at mobile size. The only non-GET calls were to MCP. All three public Issues remained open.

Use the clean-install and public-image commands below to reproduce these checks. The read-only image was tested separately from the Internet-facing deployment.

## Monday Rescue Plan · December 16, 2026

A clean clone with candidate `253a68e` passed all 31 tests without skips. The x86-64 Sandcovery run used SCO Community 2026.1-1.7.3 and the pinned December 11 data. The [independent CSV allocator](tests/test_rescue.py) compares each blocked order ID, including partially shipped lines. The four scenarios leave **23 / 13 / 0 / 0** committed orders blocked and **29 / 18 / 6 / 0** requested orders blocked for 0 / 20 / 50 / 63 additional packs. Ties between inbound shipments favor the earlier commitment. Cocoa Ridge's December 9 shipment ranks first.

Reproduce on a clean, disposable checkout with Docker Compose, Python, Playwright Chromium and `openapi-spec-validator`. The final inspection command changes one Issue on this local instance.

```sh
./setup.sh
python3 -m unittest discover -s tests -v
python3 tests/library_docs.py
docker compose exec -T mcp python check.py
docker compose exec -T mcp python check.py --stdio
python3 tests/browser.py
python3 tests/weather_live.py
python3 tests/inspection.py --close-demo-issue
```

For the separate public-mode image, run the init method in [devcloud/compose.yaml](devcloud/compose.yaml). Use its actual base URL including the trailing slash. The checks below use the default port on a host where the local stack is stopped.

```sh
python3 tests/readonly_demo.py http://127.0.0.1:52773/rush/
python3 tests/rescue_browser.py http://127.0.0.1:52773/rush/
```

The public checks compare the nine REST responses with the nine read-only MCP tools, validate generated schemas, reject malformed scenarios, and verify both write routes return 403. Chromium checks both ship dates, order details, supplier alternatives, the 375 px layout, independent tabs and inspection reset. Public inspection leaves the underlying three Issues unchanged. The authenticated local workflow closes one Issue, leaving two open while the native high-humidity KPI stays at three.

Earlier reports below describe the features and test counts at the time of each run.

## Open-Meteo · December 16, 2026

On x86-64 Sandcovery the default simulation passed all 27 tests, including the provider parser, local date rollover, cache expiry and timeout recovery. Run the following checks on a disposable clone with Playwright, Chromium and `openapi-spec-validator`. The live checks contact Open-Meteo and use the current Harrisburg week.

```sh
./setup.sh
python3 -m unittest discover tests
python3 tests/browser.py
python3 tests/weather_live.py
docker compose exec -T mcp python check.py --live
docker compose exec -T mcp python check.py --stdio --live
./setup.sh --live
python3 tests/weather_live.py --live
./setup.sh
```

- **Comparison.** The [Open-Meteo](https://open-meteo.com/) forecast for December 16–22 had seven daily outdoor peaks above 75%. At a 375-pixel viewport the comparison displayed all seven. The simulation retained three high days and the original three Issue IDs. The unavailable state cleared the comparison and left the simulation visible.
- **Live production.** The isolated live database received seven readings through `Rush.MapForecast`. Its KPI returned seven high days and SCO created seven Issues. Switching back to the simulation restored the same three Issue IDs. Live results change with the weather.
- **Provider outage.** With the cached response cleared and the upstream unreachable, the scheduled worker logged the failure. The last forecast and Issue responses were byte-for-byte unchanged. After reconnecting, the next poll succeeded and advanced the fetch timestamp without restarting SCO.
- **Cloud image.** The public configuration passed initialization and build verification. The live comparison matched between MCP and REST, and both write routes returned 403.

Weather data by [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Counts use the app’s strict humidity threshold.

## Forecast pipeline

On December 16, 2026, a native x86-64 Sandcovery instance ran the local HTTP source against SCO Community 2026.1-1.7.3. Both a clean install and a repeat setup processed the seven readings. The SCO model API returned `SC.Data.RushForecast`. Run these queries in the **SC** namespace after setup.

```sql
SELECT Name, Category, Enabled FROM Ens_Config.Item
WHERE Name IN ('Rush.Weather', 'Rush.LoadForecast');

SELECT TOP 4 SourceConfigName, TargetConfigName, MessageBodyClassName, Status, IsError
FROM Ens.MessageHeader WHERE SourceConfigName IN ('Rush.Weather', 'Rush.LoadForecast')
ORDER BY ID DESC;

SELECT uid, humidity, risk FROM SC_Data.RushForecast ORDER BY forecastDay;
```

Both hosts were enabled under Data Integration. The batch and response each had status 9 and IsError 0. The seven daily percentages were 62, 75, 81, 89, 78, 68 and 60. The KPI counted December 13–15 as high. The 75% reading was normal.

The rollback check raised the first mapped reading to 94% and cleared the required warehouse on the last record before calling `Rush.LoadForecast.CommitWeek`. IRIS rejected the last record with error 5659. The first reading stayed at 62%, the load timestamp stayed unchanged and the Issue count stayed at three.

## December 16, 2026 · Native dashboard and inspections

The checks below cover the GitHub checkout after release 1.1.0. On a native x86-64 Sandcovery machine with four vCPUs and 8 GiB RAM, start from an empty data directory with SCO Community 2026.1-1.7.3. Use a disposable snapshot because the last command records a real inspection.

```sh
./setup.sh
python3 -m unittest discover tests
docker compose exec -T mcp python check.py
docker compose exec -T mcp python check.py --stdio
python3 tests/browser.py
python3 tests/inspection.py --close-demo-issue
```

Install `openapi-spec-validator` for schema checks and Playwright with Chromium for the browser checks. Both browser scripts expect the default local snapshot. The desktop smoke test also checks a 375-pixel viewport.

- All 23 unit and integration checks passed with no skips, including CSV comparisons and OpenAPI validation. Both MCP transports returned the eight read tools.
- The [native viewer](src/deepsee.png) displayed 52.6% expiring stock, 89 late orders and 169 of 304 on-time receipts for North Pole Confections. Closing the December 14 Issue left two open inspections and three humid days.
- The inspection test exercised cancel, missing login, invalid bodies, a blank or oversized note, an unknown ID and a repeated close. A separate check rejected an unrelated Operations Issue. The saved SCO row contained the signed-in user, note and closing timestamp.
- An unchanged forecast left the Issue closed. Changing the external mock from 89% to 91% produced one replacement alert on the next poll. Restoring 89% left three open Issues with no duplicates.
- A separate upgrade check started at `ab41bc1`, closed the December 14 Issue and reused the data directory with the new code. Both pipeline hosts were enabled and the December 14 Issue remained closed.

The separate Developer Cloud image passed `Init()` and `VerifyBuild()`. At a 375-pixel viewport the read-only dashboard showed three alerts, a link to the [native snapshot](src/deepsee.png) and no write controls. Both POST operations returned 403.

## December 16, 2026 · Automatic docs and warehouse history

### Results for [14824a0](https://github.com/Xuefeng-Zhu/sco-mcp/commit/14824a0)

| Environment | Verification | Result |
|---|---|---|
| Native x86-64 Linux on Sandcovery | AutoDocs (3), indoor history (2), API (9), Tableau views (5) | 19 of 19 passed |
| Local Compose on that host | Eight read tools over MCP HTTP and stdio | Passed on both transports |
| Developer Cloud image on that host | Build, `Rush.DevCloud.Init()`, `VerifyBuild()`, eight read operations and blocked writes | Passed |
| [Live dashboard](https://sco-mcp.developer.iris-cloud.app/rush/) | Generated OpenAPI 3.0.3, all eight REST responses validated against their schemas and compared with MCP `structuredContent` | Eight matches, issue POST returned HTTP 403 |
| [Interactive documentation](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) | Execute `GET /next_lot` with the default parameters | 93 units, expiry 2027-01-04 |

The [humidity endpoint](https://sco-mcp.developer.iris-cloud.app/rush/api/humidity_risk) returned 8, 5 and 1 days above the threshold at the receiving dock, dry storage and packing line, respectively. Three forecast alerts remain open for December 13–15. The [automatic documentation fixture](tests/fixtures/AutoDocsProof.cls) also passed its recompile test on the native x86-64 host.

### Additional IRIS checks on ARM64

- Compiled Rush.AutoDocs, Rush.API, Rush.MCP, Rush.Service and Rush.DevCloud in an isolated IRIS Community 2026.1 ARM64 container. The warehouse schema served over HTTP matched the generated public profile exactly and passed OpenAPI validation. Both Swagger UI paths, CSS and JavaScript returned HTTP 200.
- Loaded [a second dispatch class](tests/fixtures/AutoDocsProof.cls) in that container. Its inherited docs and schema responded over HTTP. A lookup of bin 12 returned `{"bin":12}`. After recompilation the schema changed from `/bins/{bin}` (integer) to `/aisles/{bin}` (string) and showed the new summary without hand-editing any OpenAPI document. [Repeat the check](docs/automatic-api-docs.md).
- Ran `python3 tests/test_autodocs.py` with OpenAPI validation and `python3 tests/test_history.py`. All five checks passed. The [zone dataset](src/data/warehouse-humidity.csv) gives 8, 5 and 1 high days across three zones. The cloud image check validates that ranking and the generated public schema before marking a build ready.
- The full x86-64 SCO image rejected the local ARM CPU. Use x86-64 Linux for the full SCO stack. The tests above separate the native Linux results from the standalone IRIS checks.

## December 15, 2026 · Initial Linux verification

The runnable revision was `b52397c`. These historical checks predate the current online demo, expanded tool list and [contest submissions](README.md#bonus-table).

## Environment and install

The development workspace was ARM without Docker. I transferred a local Git bundle through the supplied sx wrapper and cloned it on the private x86-64 Amazon Linux 2023 machine (Docker 25, Compose v2.39.4, 4 vCPU, 16 GB). The host lacked Compose initially, so I installed the v2 plugin there. The images were cached by the final run. The checkout and its durable database were new.

```sh
# From app on the development machine
tools/sync.sh verified bundle
# Equivalent remote clone command issued by the helper
git clone /root/verified.bin verified
cd verified
./setup.sh
docker compose ps
```

Observed `[SC|sco-mcp] Activate SUCCESS`, `Fact table built: 1,777 fact(s)`, `RUSH READY`, then the dashboard and MCP URLs. SCO and gateway reported healthy. Weather and MCP were up and serving requests. Only loopback ports 52773 and 8000 were published. On the earlier trial clone, repeating setup and cycling Compose down/up preserved the data and alert IDs.

I ran `SELECT COUNT(*)` on each imported SC_Data table via `docker compose exec -T sco iris session IRIS -U SC`. The 17 counts matched the pinned files, totaling **30,938** rows. These include 120 inventory lots, 1,510 purchase orders, 1,777 supply shipments, 2,786 supply shipment lines and 3,620 sales orders. No organizer CSV is tracked. The `bi/data` files are the derived Tableau extract.

## Functional checks

```sh
python3 tests/test_api.py
# Ran 7 tests in 1.014s
# OK
for day in 10 11; do
  curl -su superuser:SYS "http://localhost:52773/rush/api/next_lot?product=PART004&today=2026-12-$day"
done
```

| Today | Exclude through | Selected expiry | Units |
|---|---|---|---|
| 2026-12-10 | 2026-12-31 | 2027-01-01 | 70 |
| 2026-12-11 | 2027-01-01 | 2027-01-04 | 93 |

The January 1 lot expires at 11:05. All of day 21 is excluded. Tests also compare every stocked product against an independent CSV sort, check invalid dates, missing product, wrong location and fully expired stock.

```sh
curl -su superuser:SYS 'http://localhost:52773/api/sc/scbi/v1/kpi/values/RushOnTime?expandDimension=supplier'
curl -su superuser:SYS http://localhost:52773/rush/api/humidity_risk
docker compose logs weather
curl -su superuser:SYS http://localhost:52773/rush/api/list_issues
```

`SELECT name,status FROM SC_Core_Analytics_KPI.KpiDefinition` returned RushOnTime and RushHumidDays, both Active. Native raw/base counts by SUP-0001 through SUP-0006 were 169/304, 165/292, 185/276, 160/259, 153/267 and 162/269. These match the CSV test using shipment lines and purchase orders. The receipt denominator is 1,667.

Weather logged HTTP 200 for `/forecast?start=2026-12-11&location=LOC-WARE-001` at 10:55:28 and 10:56:28 UTC. The service counter `^Rush("polls")` reached 2. The KPI gave 3 high days. Exactly 75% was normal. The Issue IDs matched the [first-poll transcript](docs/mcp.txt) after the second poll. I also checked the native records directly.

```sql
SELECT triggerObjectId, COUNT(*) FROM SC_Data.Issue
WHERE source='RushWeather' AND status='open' GROUP BY triggerObjectId
-- LOC-WARE-001/2026-12-13   1
-- LOC-WARE-001/2026-12-14   1
-- LOC-WARE-001/2026-12-15   1
```

### Tableau views

On December 16, 2026, the same clean-clone steps on a new x86-64 host installed the `Rush_BI` views with the package. `python3 bi/export.py` returned SupplierOnTime 6, LateShipments 1,082, SupplyShipments 1,777, ExpiringLots 119 and HumidityAlerts 7 rows. `tests/test_api.py` (9 tests) and `tests/test_bi.py` (5 tests) passed. The bi/compose.jdbc.yaml override published port 1972 on loopback. Via `intersystems-irispython` DB-API from another container, the counts matched, and North Pole Confections showed 55.6%.

## MCP and dashboard

```sh
docker compose exec -T mcp python check.py > /tmp/http.txt
docker compose exec -T mcp python check.py --stdio > /tmp/stdio.txt
diff /tmp/http.txt /tmp/stdio.txt
# No differences
# This additional check intentionally creates one demo Issue
docker compose exec -T -e READ_ONLY=false mcp python check.py --stdio --write
curl -su superuser:SYS http://localhost:52773/rush/ | head -5
python tests/browser.py  # optional separate Python environment with Playwright and Chromium
```

Both SDK sessions negotiated 2025-11-25, listed seven annotated read tools and called each successfully. [Full output](docs/mcp.txt) was captured before enabling writes. The opt-in check exposed the eighth tool and created Operations Issue `976a7fc8-812f-4600-8086-01645a234009`. A POST with an empty JSON object returned 400.

Curl returned the CrunchCo HTML. Headless Chromium through the gateway showed 52.6% expiring, 89 late orders, eight revenue rows, six supplier rows and three alerts. The 375px viewport had no horizontal overflow and the picker handled an unknown product. The [screenshot](docs/dashboard.jpg) was identical across two test runs.

## Findings and remaining work

- **Possible SCO 1.7.3 diagnostic output bug.** In an SC terminal after installation, run the lines below. The internal KPI implementation writes a full request dump before the JSON result. The native HTTP endpoint still returns clean JSON. Rush.Service uses a synthetic request and redirects the diagnostic output to /dev/null during this call. This is an internal API dependency to retest on upgrade.

  ```objectscript
  set %request=##class(%CSP.Request).%New(),%response=##class(%CSP.Response).%New()
  set %request.Data("expandDimension",1)="supplier"
  write ##class(SC.Core.API.KPI.KpiApiImpl).GetKpiValue("RushOnTime").%ToJSON()
  ```

- The native KPI curl above returns integer 68 for 185/276 (67.03%). This looks like upward rounding. Check intended behavior with the vendor before filing. The dashboard derives 67.0% from the native counts.
- Anonymous access returned 401 without a browser challenge on the unmodified gateway. Setup adds the Basic challenge for /rush/. The demo image also needs the IPM mapping in SC. These are installation observations.
- The SDK emits a nonfatal Pydantic settings warning about the lifespan annotation on stderr. Both transports passed. Desktop client applications themselves, ARM and other host platforms were not tested.
- The app targets this static contest snapshot and one warehouse. Deduplication assumes the configured single polling worker. The optional Open-Meteo source measures outdoor risk. Production deployment would need identity, TLS, operational monitoring, appropriate provider terms and local indoor sensors. The MCP write confirmation is a client responsibility.
