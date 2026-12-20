# Which part of the warehouse needs attention first?

The [indoor readings](../src/data/warehouse-humidity.csv) are a synthetic extension to the contest snapshot. They represent 63 daily peaks at the Harrisburg warehouse, `LOC-WARE-001`, over November 20 through December 10, 2026. They are simulated examples for the three zones, with damp spells around November 23, November 30 and December 8. They are not measured weather observations.

| Zone | Days above 75% | Highest daily peak |
|---|---:|---:|
| Receiving dock | 8 of 21 | 86% |
| Dry storage | 5 of 21 | 84% |
| Packing line | 1 of 21 | 77% |

Open [humidity risk](https://sco-mcp.developer.iris-cloud.app/rush/api/humidity_risk) or use the MCP tool of the same name. Sam can start at the receiving dock, then check dry storage before the December 14 forecast peak. A reading exactly at 75% does not count as a breach.

The new table uses one row per `location`, `day` and `zone`. The location matches the SCO warehouse. The added `peak_rh` column records the highest indoor relative humidity for that zone on that day, as a percentage. The forecast tells Sam when to check the building. This history tells Sam which zone to inspect first. [The calculation](../src/humidity.py) considers only the 21 days **before** the snapshot for warehouses in the current forecast. It reports the available observation count, rejects duplicate days and invalid percentages, and sorts by breach count, peak, warehouse and zone. Outside the sample window it returns an empty history. Historical peaks never create new issues.

The [optional Open-Meteo mode](../README.md#open-meteo) supplies outdoor forecasts and leaves the simulated indoor history unchanged.

The separate [mock forecast](../weather/server.py) runs in its own container for local Compose. Developer Cloud computes the same seven values in the SCO process. Both inputs go through the [SCO Data Integration pipeline](../README.md#humidity-data-integration), which writes the forecast and Issues before rebuilding the cube. On the December 11 snapshot the forecast has three high days, December 13–15, with an 89% peak on December 14. To check the history independently, run `python3 tests/test_history.py`.
