# Build brief for Claude Code: a connector anyone can add to Claude

## Goal

Turn this repository into a **hosted, read-only MCP connector** that any Claude user can add by pasting one URL, and that searches a catalog filled with **real secondhand ski listings**.

How a user will add it once it is live:

- **Claude (web or desktop), Pro or Max plans:** Customize > Connectors > "+ Add" > "Add custom connector", then paste the server URL including its path, for example `https://<your-host>/mcp`.
- **Team or Enterprise plans:** an owner adds it under Organization settings > Connectors.
- **Claude Code:** `claude mcp add --transport http ski-catalog https://<your-host>/mcp`

The server must therefore be reachable on the public internet over HTTPS, using MCP's Streamable HTTP transport.

Read `CLAUDE.md` first and follow its rules, especially rule 1 (keep the evaluation honest) and rule 3 (data sources).

## Work in this order. Finish each phase, run the tests, and commit before starting the next.

### Phase 1: Fix the extraction bugs found on real listings

The real-listing test (`data/real_listings_evo.json`, `data/real_gold_evo.json`) scored 80%. Its errors are listed in `evals/eval_report.md`.

1. **Freeze a new test set first.** The evo set becomes development data once you fix bugs against it. Before changing any code, ask the user to collect 10–15 more real listings from a different source (for example REI Re/Supply used snow gear) into `data/real_listings_<source>.json`, and to label them in `data/real_gold_<source>.json` in the same format. Do not open those files while fixing bugs.
2. Write failing tests, then fix:
   - "Ski Bindings" in a name means bindings, not skis.
   - A width in mm on bindings is the brake width, not a ski waist width. Store it as `brake_width_mm`.
   - The "W" suffix on a model name ("90 C W", "Cruise 95 W") means women's.
   - Add the missing brands: Dalbello, Faction, POC, Tyrolia, Arc'teryx, Scarpa, Dynafit, Season, Lib Tech, GNU, Jones, CAPiTA, Union.
   - Add snowboard boots and snowboard bindings as categories.
3. **Source adapters.** Create `ski_catalog/sources/` with one small module per source. Each adapter maps that source's own fields to the catalog schema. The first is `evo.py`, which maps evo's condition grades using evo's Gear Condition Guide: New Blem and Damaged Packaging → new, Premium → like new, Standard Plus → excellent, Standard → good, Value → fair, Bargain Bin → worn. Listings with no source go through the existing free-text rules.
4. Add a `source` field to every record (`evo.com`, `seller`, `synthetic`), and show it in search results.
5. Run `python evals/run_evals.py`. Report development, held-out and new real-test scores separately in the README.

**Done when:** all tests pass; the evo set scores at least 95% as development data; the new real test set has been scored once with the code frozen, and that number is reported as it came out.

### Phase 2: Remote MCP server

1. Check which version of the `mcp` Python SDK is installed (`pip show mcp`). In 2.x the server class is `MCPServer` in `mcp.server.mcpserver`; in 1.x it is `FastMCP` in `mcp.server.fastmcp`. Keep `server.py` working with both.
2. Add a Streamable HTTP mode served at the path `/mcp`, chosen by an environment variable (for example `TRANSPORT=http`, `PORT=8000`). Local stdio mode must keep working.
3. Add a `GET /health` endpoint that returns the listing count.
4. Keep the four tools read-only and give each one an annotation that marks it read-only. Clamp `limit` to at most 25 and return clear errors for bad filter values.
5. Add basic per-IP rate limiting (for example 60 requests a minute).
6. Load the catalog read-only from `catalog.db`, built at deploy time.
7. Tests: an HTTP test that starts the server, connects with the MCP client over Streamable HTTP, lists the tools and runs one search.

**Done when:** `TRANSPORT=http python server.py` serves `/mcp`; the HTTP test passes; MCP Inspector (`npx @modelcontextprotocol/inspector`) can connect to `http://localhost:8000/mcp` and call `search_catalog`.

### Phase 3: Deploy

1. Add a `Dockerfile`. It installs the requirements, builds `catalog.db` and runs the HTTP server.
2. Ask the user which host to use (for example Render, Fly.io, Google Cloud Run or Railway). Write the deploy config for that host and the exact steps in the README. Do not create accounts or paid resources yourself.
3. After the user deploys, test the public URL with MCP Inspector, then with `claude mcp add --transport http ski-catalog https://<host>/mcp`.
4. Add a "Use it in Claude" section to the README with the URL and the steps under Goal above.

**Done when:** a Claude user can add the URL as a custom connector and get real listings back for "find me used all-mountain skis around 160cm".

### Phase 4: Prove it with agents (evidence for the report)

1. Write `evals/agent_tasks.md` with 10 buyer requests written the way people talk ("I need boots for my wife, she's a 24.5, nothing beat up, under $250").
2. For each one, record by hand what Claude returned **with** the connector and **without** it (web search only). Note whether the answer had the right size, condition and price, and whether it linked a real listing.
3. Summarize the comparison in the README. This repeats the Thanksgiving test that started the project, now with the catalog in place.

### Phase 5 (Spring 2027, not before Friday): selling through agents

Design only, no code yet. Write `docs/seller_tools_design.md` covering:
- `create_listing` and `update_listing` tools that ask for missing fields before publishing (from the Dec 1 interview);
- OAuth sign-in for sellers (Claude custom connectors support OAuth);
- shipping and a starter pack for sellers (Dec 1 interview);
- live feeds from 1–2 partner marketplaces (Dec 1 interview);
- stable category pages that agents can rely on while individual items sell (Dec 9 interview).

## Out of scope

Payments, user accounts for buyers, automatic web crawling, and storing any personal data about sellers.
