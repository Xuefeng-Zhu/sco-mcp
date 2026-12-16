# Automatic interactive documentation for IRIS REST

[Community Opportunity DPI-I-767](https://ideas.intersystems.com/ideas/DPI-I-767) asks for an interactive API page that stays in sync with the dispatch class. [Rush.AutoDocs](../src/Rush/AutoDocs.cls) extends `%CSP.REST`. An application opts in by inheriting that class. It does not modify IRIS or unrelated applications.

## Try the warehouse API

1. Open [Swagger UI](https://sco-mcp.developer.iris-cloud.app/rush/api/docs) and expand **GET /next_lot**. Choose **Try it out**.
2. Use `PART004` at `LOC-WARE-001`. With `today=2026-12-10`, the 70 units expiring January 1 are eligible. Change the date to `2026-12-11`. The same lot now has exactly 21 days remaining, so the response selects 93 units expiring January 4.
3. Open [the generated document](https://sco-mcp.developer.iris-cloud.app/rush/api/openapi.json). The public demo offers nine read operations. The authenticated checkout also documents two writes. Executing them creates a real local Issue or records a completed inspection on an open humidity Issue.

## How a new class gets a docs page

The [minimal example](../tests/fixtures/AutoDocsProof.cls) has one route. It contains no documentation endpoints or OpenAPI file.

- Inherited `OnPreDispatch` serves `/docs`, `/docs/`, `/openapi.json` and the bundled Swagger UI assets. The web application's authentication applies to them.
- Each schema request reads the installed `UrlMap` from `%Dictionary.XDataDefinition` and the method names, formal arguments and comments from `%Dictionary.MethodDefinition`. [Embedded Python](../src/autodocs.py) translates the routes into OpenAPI 3.0.3. Refreshing the page picks up recompilation changes.
- The first line of a method comment supplies its summary. A colon capture such as `/bins/:bin` becomes `/bins/{bin}`. Argument order and types supply the path parameter schemas. Query parameters read from the HTTP request can be described with one `/// @query` JSON annotation each, as in [NextLot](../src/Rush/API.cls).
- The default prefix is empty. Rush.API sets `DocsPrefix` to `/api` and `DocsServer` to `/rush/api`, separating warehouse calls from dashboard and MCP traffic. Optional [body and response models](../src/warehouse-schemas.json) are keyed by handler. They contain no paths, verbs or operation IDs.
- The base class handles direct `Route` entries and named path captures. Custom route forwarding, arbitrary regex captures and inferred JSON response fields are outside this implementation. The helper and Swagger assets must be available under `/rush/src`, as mounted by setup. The security settings here cover this project's Basic and public profiles.

## Reproduce a route change

Use a disposable local SC installation after `./setup.sh`. The following steps compile only the test class. They do not register a new web application or change Rush.API.

```sh
docker compose cp tests/fixtures/AutoDocsProof.cls sco:/tmp/AutoDocsProof.cls
docker compose exec -T sco iris session IRIS -U SC <<'IRIS'
do $system.OBJ.Load("/tmp/AutoDocsProof.cls","ck")
write ##class(Examples.AutoDocsProof).CurrentSpec(),!
halt
IRIS
```

The schema includes `/bins/{bin}` with an integer parameter. Change the route, comment and type in a temporary copy, then recompile.

```sh
sed 's@/bins/:bin@/aisles/:bin@;s/Look up a warehouse bin/Find an aisle/;s/bin As %Integer/bin As %String/' \
  tests/fixtures/AutoDocsProof.cls > .runtime/AutoDocsProof.cls
docker compose cp .runtime/AutoDocsProof.cls sco:/tmp/AutoDocsProof.cls
docker compose exec -T sco iris session IRIS -U SC <<'IRIS'
do $system.OBJ.Load("/tmp/AutoDocsProof.cls","ck")
write ##class(Examples.AutoDocsProof).CurrentSpec(),!
halt
IRIS
```

The only path is now `/aisles/{bin}`, the parameter is a string and the summary says **Find an aisle**. No specification rebuild command is required.

Run `python3 tests/test_autodocs.py` for the generator tests. Install `openapi-spec-validator` in the test environment to validate both security profiles. The [IRIS verification notes](../STATUS.md) record the HTTP checks.

## Verify reuse outside the warehouse

After local setup on a disposable instance, run `python3 tests/library_docs.py`. It compiles [Examples.Library](../tests/fixtures/Library.cls) in SC and reads the generated specification through the IRIS dictionary. The test checks the title, summary and the path `/books/{isbn}/loans/{day}` with a string ISBN and a date. The fixture adds no web application and no warehouse schema. It stays in the disposable namespace.
