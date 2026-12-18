# Secondhand Ski Agent Catalog

**MBA 293 Applied Agentic AI Independent Study, Fall B 2026** (Oct 26 – Dec 18)
Jose Francisco Martinez · Faculty sponsor: Prof. Alexandre Mas · 1 unit (45 hours)
Code: https://github.com/Cisco071/ski-agent-catalog · Live connector: https://ski-catalog.onrender.com

A niche product catalog that AI agents query directly instead of browsing the web, starting with secondhand ski gear. It turns messy free-text listings ("salomon qst 98 171 cm good condition") into structured, agent-readable records and exposes them to Claude through an MCP server.

**This is a prototype.** Its listings were collected by hand from two public sites to test one question: do AI assistants give better answers about secondhand gear when they can query a structured niche catalog instead of the open web? The long-term product, which continues in AI Entrepreneurship (Spring 2027), is a vendor-to-agent marketplace:
- **Small vendors of used equipment** (local shops, consignment stores, individual sellers) enter their own inventory, with the catalog asking for the missing details (size, condition, brand) before a listing goes live.
- **AI agents** search that inventory on behalf of buyers and send them to the vendor, so a shopper with a specific need and a tight budget finds the right item without hours of searching.
- **Skis first, then other sports** (bikes, climbing, golf and other gear with sizes and condition grades), reusing the same structure.

## Use it in Claude

The catalog is a read-only MCP connector. Its URL is **`https://ski-catalog.onrender.com/mcp`** (live on Render's free plan since Dec 16, 2026; the first request after 15 idle minutes can take up to a minute while it wakes up). Open **https://ski-catalog.onrender.com** in a browser for the landing page.

- **Claude (web or desktop), Pro or Max plans:** Customize > Connectors > "+ Add" > "Add custom connector", then paste the URL including `/mcp`.
- **Team or Enterprise plans:** an owner adds it under Organization settings > Connectors.
- **Claude Code:** `claude mcp add --transport http ski-catalog https://ski-catalog.onrender.com/mcp`

Then ask, for example: "Find me used all-mountain skis around 160cm." Claude searches the catalog and links the real listings it finds. The catalog holds 1,027 real listings (14 from evo.com, 1,013 from SidelineSwap), collected by hand on Dec 16–17, 2026; some may have sold since, so check the original page.

**Someone new starts at the server's address.** Opening it in a browser (without `/mcp`) shows a landing page that says what the catalog is, gives the connector address with a copy button, the steps for Claude, Claude Code and other MCP apps, three example requests, what is in the catalog now, and when it was last updated. Each example is checked by a test to find at least one real listing, so the page never promises what the catalog does not have.

![The live landing page at https://ski-catalog.onrender.com, on a narrow screen](docs/images/landing_page.jpg)

## Contents

1. [Problem](#1-problem)
2. [User research](#2-user-research)
3. [What was built](#3-what-was-built)
4. [Run it](#4-run-it)
5. [Evaluation results](#5-evaluation-results)
6. [Hours report](#6-hours-report)
7. [Limitations and next steps](#7-limitations-and-next-steps)
8. [Repository map](#8-repository-map)

## 1. Problem

AI shopping agents cannot reliably find secondhand gear. We saw this first-hand while defining the problem: over the week before Thanksgiving we spent about two hours, across several attempts, trying to get AI agents to find used ski equipment for a trip, and they could not find what we wanted.

Agents trust stable, structured product data. Secondhand listings are free text on short-lived pages, so agents skip them or describe them badly.

**Scope history: how the idea was narrowed.** The project started broader than a ski catalog. Each step below narrowed it:

| Date | Step | What came out of it |
|---|---|---|
| Oct 30 and Nov 1 | **Prototype in Lovable** (solo): **Merchant Ready**, built during the Haas Tech and AI Summit 2026 on Oct 30 (2 hours) and explored further on Sunday, Nov 1 (1 hour). For online stores in Mexico and Latin America: it audits a store's catalog, from its URL (a sample of up to 8 product pages) or an uploaded CSV, checks whether AI shopping assistants such as Google AI Mode and Gemini can find and buy its products, and suggests fixes in Spanish and English that the merchant approves and exports as CSV. [Live prototype](https://ai-ready-merchant-compass.lovable.app); screenshot below. | Scoring sites is not the solution: a low score does not make a site's products any easier for an agent to use. What agents need is the sellers' content itself, moved out of individual sites into a shared repository that connects sellers and agents. That became the core idea of this project. |
| Nov 3 | **Meeting with a classmate** (co-builder at the time). | Proposed a layer that lets AI agents find each other and exchange work with a verifiable record of what each side authorized. The scope was sent to Prof. Mas, who confirmed it was in scope. |
| Nov 10 | **"Applied AI chat" with the co-builder and an Evening & Weekend MBA student** (12:00–12:30, per the calendar), who was going to join the team. | Kept building the idea together. The three-person team did not move forward. |
| After Nov 10 | **The co-builder left the project.** | The project continued with Francisco as the sole author, and with the AI Entrepreneurship team for the weekly touchpoints from Dec 2. |
| Nov 12 onward | **Narrowing through research** (section 2). | From the agent-to-agent layer to its first piece: finding trustworthy, structured information about what is for sale, starting with one niche (secondhand ski gear) chosen from the Thanksgiving test and the Dec 1 interview. |

The Lovable prototype and the meetings with the co-builder are prework: they set the problem but share no code with this repository.

![Merchant Ready, the Lovable prototype: "Are your products ready for AI shopping assistants?"](docs/images/lovable_merchant_ready.jpg)

*Merchant Ready (Lovable, Oct 30 2026). It audits one merchant's site at a time; this project instead collects listings from many sellers into one catalog that agents can query.*

**Success criteria**

- Turn free-text listings into structured records with the fields a buyer filters on, measured against hand labels on listings the rules never saw.
- Let Claude search the catalog through MCP with size, budget and condition filters, measured by precision and recall on realistic buyer requests.
- Never send an agent to a dead link when an item sells.

## 2. User research

| Date | Activity | Who | What we learned |
|---|---|---|---|
| Nov 12 | AI Entrepreneurship Meetup and Founder Matching (2 h) | Peers who may join the class and the team | Discussed the agent catalog idea and early feedback. |
| Week before Thanksgiving | Problem definition (2 h over several attempts) | Our team | AI agents could not find the used ski gear we were looking for. |
| Dec 1 | Interview | Haas MBA classmate | Start with one category (secondhand ski gear and clothing); see below. |
| Dec 9 | Interview | Product team lead at a DTC e-commerce brand (5 years in e-commerce) who recently connected its catalog to OpenAI | How agents read catalogs and why secondhand listings fail; see below. |
| Week of Dec 7 | Mystery shopping (1 h) | Staff at a store that sells used ski equipment | How used gear is priced, described and sold in person. |
| Dec 2, 9, 16 | Weekly team meetings (1 h each) | Team continuing the project in AI Entrepreneurship, Spring 2027 | Scope, design and next steps. |

Interviews were tracked in the team's interview tracker, with notes recorded in Granola.

**Findings from the Dec 1 interview (Haas MBA classmate)**

| Finding | What we did with it |
|---|---|
| Focus on one product category, for example secondhand ski gear and clothing. | The catalog starts with ski gear: skis, boots, bindings, snowboards, helmets, goggles, poles and ski clothing. |
| Get as many products as possible into the catalog and keep it updated live, at first by partnering with one or two niche secondhand marketplaces. | Next step: a live feed from a partner marketplace (section 7). |
| Agents should be able to upload and sell items, not only buy. | Next step: seller-side tools (section 7). The current tools are read-only for buyers. |
| Make selling frictionless; packaging and shipping are a likely blocker, so consider a starter pack for new sellers. | Listings are local pickup for now; shipping is a next step (section 7). |

**Findings from the Dec 9 interview (e-commerce product team lead), and the design choice each led to**

| Finding | Design choice |
|---|---|
| Agents read stable, policy-rich pages (FAQ, shipping, returns) before product pages; that is where their confidence in a seller comes from. | Every record gets auto-generated FAQs: size, condition, bindings, pickup, availability. |
| Secondhand listings fail with agents: new unindexed URLs, free-text descriptions, stock of one, changing prices, listings that vanish, logins that block crawlers. | An enrichment step turns free text into structured fields a buyer filters on. |
| Registered catalogs such as OpenAI's are queried before the open web, which saves tokens, but they are built for brands with stable SKUs. The brand saw roughly 5–10% more visitors and conversion after registering its best-sellers, though it is hard to isolate the cause. | A niche catalog that agents query directly, exposed to Claude as an MCP server. |
| Good secondhand items sell within a day, while agents reward stability. Suggested fix: surface stable category-level pages and redirect to live stock. | Each listing maps to a stable category page (for example `/c/skis/170-179cm/all-mountain`); a sold item returns that page with live alternatives. |
| Enrich listings at onboarding: ask sellers for the original product link and purchase date. | Each record lists its missing fields and the exact questions to ask the seller. |

## 3. What was built

| Piece | File | What it does |
|---|---|---|
| Enrichment | `ski_catalog/enrich.py` | Extracts brand, model, category, length, waist width, boot size, binding brake width, condition, gender and year from free text; builds a title, FAQs and a stable category page; lists missing fields and questions for the seller. |
| Source adapters | `ski_catalog/sources/` | One small module per source maps that source's own fields to the catalog; `evo.py` reads evo's condition grades with evo's Gear Condition Guide; `sidelineswap.py` reads SidelineSwap's own category (from the listing link) and its New/Used field. Listings from a source without an adapter use the free-text rules. Every record keeps its `source` (`evo.com`, `seller`, `synthetic`), shown in search results. |
| Catalog | `ski_catalog/catalog.py` | SQLite with full-text search and structured filters (size, budget, minimum condition, gender). Sold items are hidden from search and redirect to their category page. |
| MCP server | `server.py` | Four read-only tools for Claude: `search_catalog`, `get_listing`, `browse_category`, `list_category_pages`. Runs over stdio locally, or as a hosted connector over MCP Streamable HTTP at `/mcp`, with a `/health` endpoint and per-IP rate limiting. Every tool is annotated read-only, `limit` is capped at 25, and bad filter values get a clear error. Its instructions tell Claude to turn a request into filters, quote price, condition and source, and link the original listing. |
| Evaluation | `evals/run_evals.py` | Scores enrichment and search against hand labels; writes `evals/eval_report.md`. A frozen real test set is scored only once, on request (`--score-test-set`). `evals/check_test_set.py` and `evals/label_test_set.py` help collect a new test set without the code author seeing it. For Phase 4, `evals/answer_key.py` writes what the catalog really holds for each buyer request (the truth each assistant answer is scored against) and `evals/summarize_agent_tasks.py` checks and totals the hand-scored runs in `evals/agent_tasks.md`. |
| Tests | `tests/` | 198 automated tests, including one that starts the server over stdio the way Claude Desktop does and one that starts it over Streamable HTTP the way a hosted connector runs. |

**Course foundations applied (MBA 290T)**

- *Agent tools and permissions:* the catalog is reached only through narrow, read-only MCP tools with typed arguments.
- *LLM behavior and retrieval:* structured fields and filters give the model reliable facts to quote instead of free text to interpret.
- *Evaluation:* hand-labelled answers, a held-out set written after the rules were frozen, precision and recall per buyer request.
- *Traceability:* each record keeps the seller's original text, its missing fields and its source.
- *Workflow design:* a cheap deterministic first pass, with seller follow-up for gaps, before any more expensive model call.

**Data.** The development and held-out listings in `data/` are synthetic examples written for this project, modelled on typical marketplace posts. `data/real_listings_evo.json` holds 14 real listings copied by hand from evo.com's public used ski gear pages on 2026-12-16, and `data/real_listings_sidelineswap.json` 13 from SidelineSwap on Dec 16–17 (product name, size, condition, price and link only). On Dec 17, 100 more SidelineSwap listings were collected by hand: 75 are in the catalog (`data/real_listings_sidelineswap_dec17.json`) and 25, picked at random, were a fresh test set kept out of the catalog until it was scored once on Dec 17; they are now in the catalog too (`data/real_listings_sidelineswap2.json`, see `docs/test_sets.md`). Later on Dec 17, Francisco collected 1,000 more: he took screenshots of SidelineSwap's public listing pages and had an AI assistant transcribe them into rows (no automated crawling), so transcription errors are possible; 900 are in the catalog (`data/real_listings_sidelineswap_dec17b.json`) and 100, picked at random, are the next test set, kept out of the catalog until it is scored (`data/real_listings_sidelineswap3.json`). Each listing records when it was `collected`; `posted` is when the seller listed it. No personal seller data is stored. The project was built with Claude as a coding assistant.

## 4. Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m ski_catalog.build      # builds catalog.db from data/raw_listings.json (synthetic)
.venv/bin/python -m pytest                 # 198 tests
.venv/bin/python evals/run_evals.py        # writes evals/eval_report.md
```

**Connect it to Claude Desktop.** Add this to `claude_desktop_config.json` (Settings > Developer > Edit Config) with your own path, then restart Claude Desktop:

```json
{
  "mcpServers": {
    "ski-agent-catalog": {
      "command": "python3",
      "args": ["/absolute/path/to/ski-agent-catalog/server.py"]
    }
  }
}
```

Then ask, for example: "Find me used all-mountain skis around 175cm under $400 near Tahoe."

**Run it as a remote connector (Streamable HTTP).** The public connector serves real listings only: the 27 hand-collected evo.com and SidelineSwap listings, never the synthetic examples.

```bash
.venv/bin/python -m ski_catalog.build --real        # catalog.db from data/real_listings_*.json
TRANSPORT=http PORT=8000 .venv/bin/python server.py # MCP at http://localhost:8000/mcp
curl http://localhost:8000/health                   # {"status":"ok","listings":27,"in_stock":27}
```

| Variable | Default | Meaning |
|---|---|---|
| `TRANSPORT` | `stdio` | `http` serves MCP Streamable HTTP at `/mcp` |
| `HOST`, `PORT` | `127.0.0.1`, `8000` | where it listens (`HOST=0.0.0.0` in a container) |
| `CATALOG_DB` | `catalog.db` | catalog to open, read-only; in HTTP mode it must already exist |
| `RATE_LIMIT` | `60` | requests per minute per client IP (`/health` is exempt) |
| `CLIENT_IP_HEADER` | none | header with the real client IP, set by a proxy that overwrites what the caller sends (Render: `cf-connecting-ip`). `X-Forwarded-For` is never trusted: callers can set its first entry. |
| `ALLOWED_HOSTS` | none | optional comma-separated Host names to accept (DNS-rebinding protection) |
| `PUBLIC_URL` | Render's `RENDER_EXTERNAL_URL`, else the request's host | the address shown on the landing page at `/` |

### Deploy to Render

The repository includes a `Dockerfile` and a Render Blueprint (`render.yaml`). The image installs the requirements, builds `catalog.db` from the real listings only, makes it read-only, and runs the HTTP server as a non-root user. Render's free plan is enough. A free service sleeps after about 15 minutes without traffic, so the first request after that can take up to a minute.

1. **Put the repository on GitHub.** Create an empty repository at github.com/new (private is fine), then:
   ```bash
   git remote add origin https://github.com/<you>/<repo>.git
   git push -u origin main
   ```
2. **Create the service on Render.** Sign up at render.com with your GitHub account, then go to Dashboard > New > Blueprint, pick the repository and click Apply. Render reads `render.yaml`: a free Docker web service named `ski-catalog`, health check `/health`, `RATE_LIMIT=60`, and `CLIENT_IP_HEADER=cf-connecting-ip`.
3. **Wait for the deploy to go live,** then open `https://ski-catalog.onrender.com/health`. It should show `{"status":"ok","listings":27,"in_stock":27}`.
4. **Test the public URL:**
   ```bash
   npx @modelcontextprotocol/inspector --cli https://ski-catalog.onrender.com/mcp --transport http --method tools/list
   claude mcp add --transport http ski-catalog https://ski-catalog.onrender.com/mcp
   ```
5. **Put the URL in "Use it in Claude"** at the top of this README.

Every push to `main` redeploys. To add listings, add `data/real_listings_<source>.json` and push; the catalog is rebuilt during the deploy.

**Rate limiting on Render.** Traffic reaches the app through Cloudflare and Render's load balancer. Render appends to `X-Forwarded-For` instead of replacing it, so its first entry is whatever the caller sent. The server therefore keys its limit on `CF-Connecting-IP`, which Cloudflare overwrites on every request.

The server works with the `mcp` Python SDK 2.x (`MCPServer`) and 1.x (`FastMCP`); it was tested with 2.3.0.

**Checked with MCP Inspector** (`npx @modelcontextprotocol/inspector --cli`, v2.19.0, 2026-12-16) against `http://localhost:8000/mcp` on the real catalog:
- `tools/list` shows the four tools, each with `readOnlyHint: true` and `destructiveHint: false`.
- `search_catalog` for all-mountain skis of 150–170cm (waist 85–105mm) returns the evo listing Line Pandora 92, 161cm, $323.97, like new, with its link.
- A bad filter (`min_condition=mint`) returns a tool error that lists the allowed values.

**Checked again on the public URL** (MCP Inspector CLI, 2026-12-17) against `https://ski-catalog.onrender.com/mcp`: the same four read-only tools, and a search for 150–170 cm skis returns five real listings, led by the Line Pandora 161 cm, $323.97, from evo.com.

Many real listings don't state a waist width, so a strict "all-mountain" filter finds few of them. A length-only search for 150–170cm returns five. `catalog.db` is no longer committed: it is built locally on first run and at deploy time.

## 5. Evaluation results

**On 25 new real SidelineSwap listings that the rules were never changed against, the catalog extracted 97% of fields correctly (169 of 175).** That is the honest number. The 25 were picked at random from 100 hand-collected listings, frozen and hashed, then labelled blind by a separate Claude agent, all before the post-Phase 4 fixes; they were scored once with the rules committed (commit `4d18c61`). The first SidelineSwap test, in Phase 1, scored 84% (76 of 91) on 13 listings. Francisco checked all 38 SidelineSwap labels by hand on Dec 17 and approved them with no corrections (`docs/test_sets.md`). Full detail is in `evals/eval_report.md`.

Scores are reported by the role each set played:

| Set | Role | Before Phase 1 | After Phase 1 |
|---|---|---|---|
| 25 real SidelineSwap listings, set 2 (Dec 17) | **Test**: frozen and labelled before the post-Phase 4 fixes, scored once | not collected | not collected; **169/175 (97%)** after the post-Phase 4 fixes |
| 13 real SidelineSwap listings (Dec 16) | Test in Phase 1, scored once; development since | not collected | **76/91 (84%)**, the Phase 1 test score; 90/91 (99%) now, after fixes made against them |
| 14 real evo.com listings | Development: Phase 1 fixes were made against these | 78/98 (80%) | 98/98 (100%) |
| 15 synthetic held-out listings | Held-out, but partly used to choose Phase 1 fixes | 91/105 (87%) | 96/105 (91%) after Phase 1; 97/105 (92%) now, after the post-Phase 4 fixes |
| 30 synthetic development listings | Development: rules written against these | 210/210 | 210/210 |

The evo and development scores are optimistic by construction. The held-out score is no longer unseen: four brands and the snowboard-boots category that Phase 1 added first appeared as held-out errors.

| Other tests | Result |
|---|---|
| Search on held-out listings, 8 buyer requests | 89% precision, 76% recall |
| Search on development listings, 15 buyer requests | 100% precision and recall |
| Agent-readable fields per listing, before and after enrichment | 0% before (only price, location and status are fields), 68% after |
| Sold items that return a live category page instead of a dead link | 2 of 2 |
| Automated tests | 198 of 198 pass |

**What the tests showed.** On the Phase 1 test (13 listings), the 15 errors came from a few causes: SidelineSwap's own New/Used field wasn't read, five brands weren't known, "Custom Shell" boots were filed as outerwear, "Snowboard or ski Goggles" as a snowboard, and "Jr" wasn't read as kids. Those were fixed after Phase 4, test-first and only against development data (`tests/test_enrich_phase4_fixes.py`), along with the catalog errors the Phase 4 runs exposed: a binding's boot-sole range read as a ski waist, a marketplace size bucket read as a pole length, and wrong "are bindings included?" answers.

On the fresh test set, 6 fields were wrong. Five are brands the dictionary doesn't know (Olin, Shred, Red, Casco, Ramy): a fixed brand list still doesn't scale, which argues for asking sellers for the brand or a model fallback. The sixth is a "Fun Girl" boot labelled kids, which the rules read as unisex (the labeller flagged it as uncertain). Under the project's evaluation rule this set is now development data too, and any next fix needs another fresh test set.

### Phase 4: Claude with and without the connector

The same 10 buyer requests (frozen before any run, `evals/agent_tasks.md`) were sent to Claude Opus in claude.ai on Dec 17, 2026: once with the ski catalog connector on and web search off, once with the connector off and web search on. Each answer was scored on five checks (size, condition, price, link, honest) against an answer key of what the catalog really holds (`evals/agent_answer_key.md`). The answers are saved word for word in `evals/agent_runs/`.

| Mode | Answers passing every check | Size | Condition | Price | Link | Honest |
|---|---|---|---|---|---|---|
| With the connector | **10 of 10** | 6/6 | 2/2 | 2/2 | 10/10 | 10/10 |
| Without it (web search) | **8 of 10** | 5/6 | 2/2 | 2/2 | 9/10 | 10/10 |

**What it showed.**
- **With the connector, every pick was a real catalog listing with its link, and Claude said plainly what the catalog lacked** ("no boots are labeled exactly 26.0", "no snowboards are listed as made for beginners"). It also caught four catalog errors from the listing text: a ski waist read from a binding range, a boot sized 27/27.5 matched as 26.5, poles stored as 140 cm but titled 155, and a wrong "bindings included" answer.
- **Without it, web search did better than expected.** It found more listings (SidelineSwap plus Bay Area Craigslist) and gave useful advice. It failed twice: request 2 was answered with skis instead of boots, and request 6's top pick linked to a store's category page, not the item.
- **The catalog was small.** With 102 listings at the time of the runs (1,027 now), the connector is limited to what is in it; the web found more and newer gear. Breadth, not accuracy, is the gap to close.

**Caveats.** The protocol asked for a new chat per request; instead each mode ran in one chat (requests 1-6 and 6-10 with the connector, all 10 without), and Claude used the account's saved memory, so later answers lean on earlier ones. The first answer with the connector came before the user asked for catalog-only answers; the rest came after. Links found on the web were not opened to check them (no automatic crawling). One run per request is a small sample. The scoring is by one person (with Claude Code), not blind.

**A first-time user (Part C).** On Dec 17 a classmate who had not seen the project started from the public address alone, added the connector and asked Claude for gear, without help. They found the steps "very intuitive", got stuck nowhere, got real listings with links, saw nothing wrong, and would use it again, because they need very specific gear on a tight budget and it saves time hunting for deals. This is one self-reported, unobserved try with no timings (`evals/agent_tasks.md`, Part C).

## 6. Hours report

The 45-hour requirement is tracked in the hours log (`docs/hours_log.csv`; an Excel copy with totals by task is `docs/hours_log.xlsx`, regenerated with `.venv/bin/python -m docs.export_hours_xlsx`). **52.5 hours are logged so far** (45 required); the plan below adds 2 more for documentation, for 54.5. How the hours were measured:
- Meetings and events use their calendar length.
- Each interview counts as 1 hour.
- The first build, done before the Claude Code sessions, is an estimate made afterwards (about 10 hours, split across its four rows).
- Claude Code sessions are measured from session and commit timestamps.

A test (`tests/test_hours_log.py`) checks that this table and the totals below match the CSV.

| Date | Activity | Task | Hours |
|---|---|---|---|
| 2026-10-23 | Reviewed the study plan template; wrote and submitted the independent study request | Project selection and problem definition | 2 |
| 2026-10-30 | Lovable prototype (Merchant Ready), built during the Haas Tech and AI Summit 2026: audits whether an online store's catalog is ready for AI shopping assistants and suggests fixes | Project selection and problem definition | 2 |
| 2026-11-01 | Lovable prototype, continued: learned that rating sites is not the solution, and that seller content should move into a shared repository connecting sellers and agents | Project selection and problem definition | 1 |
| 2026-11-03 | Meeting with a classmate (co-builder): scoped the agent-to-agent idea; sent the scope to Prof. Mas (confirmed in scope) | Project selection and problem definition | 2 |
| 2026-11-10 | Applied AI chat with the co-builder and an Evening & Weekend MBA student (was going to join the team): kept building the idea together; the team did not move forward and the co-builder later left the project | Project selection and problem definition | 0.5 |
| 2026-11-12 | AI Entrepreneurship Meetup and Founder Matching: discussed the agent catalog idea with peers who may join the class and the team | Project selection and problem definition | 2 |
| Week before Thanksgiving | Problem definition: over the week before Thanksgiving, tried to get AI agents to find secondhand ski gear for a Thanksgiving trip; they could not find what we wanted | Project selection and problem definition | 2 |
| 2026-11-23 | Agentic commerce ecosystem mapping, a deliverable made with the team | Research and project design | 2 |
| 2026-11-30 | Tested which idea would work: tried AI shopping assistants on real buying tasks, researched existing solutions, compared candidate niches | Research and project design | 2 |
| 2026-12-01 | User interview: Haas MBA classmate on which category to start with and how to fill the catalog and onboard sellers | Research and project design | 1 |
| 2026-12-02 | Weekly team meeting on the agentic commerce catalog | Research and project design | 1 |
| 2026-12-07 | Mystery shopping: talked with staff at a store that sells used ski equipment | Research and project design | 1 |
| 2026-12-07 | Tested which idea would work: tried AI shopping assistants on real buying tasks, researched existing solutions, compared candidate niches | Research and project design | 2 |
| 2026-12-09 | User interview: product team lead at a DTC e-commerce brand on how AI agents read catalogs and why secondhand listings fail | Research and project design | 1 |
| 2026-12-09 | User interview: frequent online shopper and seller | Research and project design | 1 |
| 2026-12-09 | Weekly team meeting on the agentic commerce catalog | Research and project design | 1 |
| 2026-12-16 | Weekly team meeting on the agentic commerce catalog | Research and project design | 1 |
| 2026-12-16 | Narrowed the project to a secondhand ski gear catalog for agents; defined fields and success criteria | Project selection and problem definition | 1 |
| 2026-12-16 | First build: enrichment step, catalog and MCP server (stdio), using Claude as a coding assistant | Implementation | 5 |
| 2026-12-16 | First build: tests and evaluation; reviewed held-out results and the evo real-listing errors (80%) | Testing, evaluation and iteration | 3 |
| 2026-12-16 | First build: wrote the delivery note, README and hours log | Documentation, hour log and submission | 1 |
| 2026-12-16 | Claude Code session, Phase 1: collected, labelled and froze 13 real SidelineSwap listings as a test set; fixed extraction bugs, added source adapters; scored the test set once (84%) | Testing, evaluation and iteration | 1.25 |
| 2026-12-16 | Claude Code session, Phases 2-3: remote MCP server over HTTP, rate limit, read-only checks, MCP Inspector test, Dockerfile and Render config | Implementation | 0.25 |
| 2026-12-16 | Documented the prework (Lovable prototype, meetings with the co-builder), filled in this log, scheduled the next work sessions | Documentation, hour log and submission | 0.5 |
| 2026-12-16 | Landing page for new users at the server address (connect steps, examples checked against real listings), walked through it as a newcomer in a browser; set up the Phase 4 agent-task sheet | Implementation | 0.25 |
| 2026-12-16 | Pushed to GitHub (private) and deployed on Render; tested the public connector and landing page from outside; fixed the connector address being cut off on phones | Implementation | 0.5 |
| 2026-12-17 | Phase 4 prep: answer key of what the catalog really holds for each buyer request, a script that checks and summarizes the scored runs, and step-by-step run instructions; wrote and froze requests 4-10 and built their answer key; checked the redeploy | Testing, evaluation and iteration | 0.25 |
| 2026-12-17 | Submission prep: removed classmates' names from the repository history, made the repository public, checked the public connector with MCP Inspector, updated the README, checked deliverables against the brief, planned the remaining hours | Documentation, hour log and submission | 0.5 |
| 2026-12-17 | Collected 113 SidelineSwap listings by hand from the public site (product name, size, New/Used, price and link only) | Implementation | 5 |
| 2026-12-17 | Loaded 100 hand-collected SidelineSwap listings: froze 25 at random as a fresh test set, added 75 to the catalog (102 live), checked every entry; SidelineSwap adapter (its own category and New/Used field), sizes re-read after a category fix, collected date | Implementation | 0.5 |
| 2026-12-17 | Phase 4: ran the 10 buyer requests in claude.ai with and without the connector (20 answers), saved and scored them against the answer key, wrote the summary in section 5 | Testing, evaluation and iteration | 1 |
| 2026-12-17 | Fresh test set: had a separate agent label the 25 listings blind and froze the labels; fixed the Phase 4 and Phase 1 errors test-first on development data; scored the test set once (97%) and added it to the catalog | Testing, evaluation and iteration | 0.25 |
| 2026-12-17 | Collected 1,000 more SidelineSwap listings: screenshots of the public listing pages, transcribed into rows by an AI assistant, then checked | Implementation | 6 |
| 2026-12-17 | Loaded the 1,000 SidelineSwap listings: checked every entry (links, duplicates, no seller data), froze 100 at random as the next test set, added 900 to the catalog (1,027 live); fixed mondo sizes read from a US size first | Implementation | 0.25 |
| 2026-12-17 | Hand-checked all 38 SidelineSwap labels written by a Claude agent (13 from Phase 1, 25 from test set 2) against each listing's text and link in a review sheet; approved with no corrections | Testing, evaluation and iteration | 1 |
| 2026-12-17 | First-time user test (Phase 4, Part C): sent a classmate the public address and a task with no help, collected their answers, recorded them with caveats | Testing, evaluation and iteration | 0.5 |
| | **Logged so far** | | **52.5** |

**Plan vs logged**

| Task | Planned | Logged so far |
|---|---|---|
| Project selection and problem definition | 4 | 12.5 |
| Research and project design | 6 | 13 |
| Implementation | 20 | 17.75 |
| Testing, evaluation and iteration | 10 | 7.25 |
| Documentation, hour log and submission | 5 | 2 |
| **Total** | **45** | **52.5** |

Problem definition took longer than planned because the idea was narrowed in several steps (section 1); implementation is under plan because Claude Code did much of the typing.

**Plan to finish (not yet logged).** Each item moves into the log above with its real time once it is done; until then it is not counted.

| When | Work | Task | Planned hours |
|---|---|---|---|
| Dec 17–18 | Prepare the submission documentation | Documentation, hour log and submission | 2 |
| | **Total planned** | | **2** |

The fixes and scoring planned at 4 hours took 15 minutes with agents, and collecting the 1,000 listings added 6, so the log is past the 48-hour target.

**After submission** (Dec 17, 2026, end of Fall B): the study continues in AI Entrepreneurship, Spring 2027, with the next steps in section 7.

## 7. Limitations and next steps

**Limitations**

- Rule-based extraction misses brands it does not know: on test set 2, Olin, Shred, Red, Casco and Ramy. A fixed brand list does not scale; vendors entering their own brand would.
- Skis listed "with bindings" but without the word "skis" can still be filed as bindings, and kids' items named without a kids word ("Fun Girl") are read as unisex.
- Two sources have adapters (evo, SidelineSwap). SidelineSwap sellers can only mark an item New or Used, and "Used" carries no grade, so 639 of the 1,027 live listings have no graded condition and drop out of "good or better" searches. Every SidelineSwap result still shows the seller's New or Used (`source_condition`: 646 Used, 367 New), and the condition answer says "marked Used, no grade given"; a grade is kept when the listing text gives one.
- The SidelineSwap labels were written by a Claude agent; one person checked them by hand and approved them with no corrections, so they have no second-reader agreement figure.
- 1,027 real listings (14 from evo.com, 1,013 from SidelineSwap), 351 of them with no recognized brand; the synthetic listings are used only for development and tests. No photos, no live marketplace feed, no payments or seller identity yet.
- The connector runs on Render's free plan: it sleeps after 15 idle minutes, and the first request after that can take about a minute. Render builds the Docker image; it was never built locally (no Docker on the build machine).
- The listings were collected on Dec 16–17, 2026, so items may have sold since; results tell Claude to confirm on the original page.

**Next steps**

Phases 1–4 of the build brief for Claude Code (`docs/CLAUDE_CODE_BRIEF.md`, with project rules in `CLAUDE.md`) are done: fixes for the bugs found on real listings, source adapters, the hosted connector, and the with/without comparison. The prototype showed that agents use the catalog well; its limit is breadth, because hand-collected listings do not scale. Continuing in AI Entrepreneurship, Spring 2027, the next steps move it from a prototype toward the vendor-to-agent marketplace described at the top:

- **Vendors enter their own listings.** Phase 5 of the brief, design first: `create_listing` and `update_listing` tools for sellers, behind OAuth sign-in and kept apart from the public read-only tools. Start with a few small used-gear shops.
- **Expand to other sports** once ski vendors use it, reusing the same listing structure with each sport's own sizes.
- Brands without a fixed list (ask the seller, or a model fallback), checked on another fresh test set frozen before any fix.

- Fill the catalog with a live feed from one or two niche secondhand marketplaces (Dec 1 interview).
- Seller onboarding that asks the missing-field questions before a listing goes live, and seller-side agent tools so agents can list items as well as buy them (Dec 1 interview).
- Shipping for sellers, possibly a starter pack with packaging (Dec 1 interview).
- A Claude fallback for listings the rules cannot parse, measured against the same held-out set.
- Test category-level pages against per-listing records to see which one agents surface more often (Dec 9 interview).
- Watch the steps a shopping agent takes when it searches and buys, to decide which signals to add next.
- Revisit the original agent-to-agent layer (discovery, agreement, payment with an authorization record) on top of the catalog.

## 8. Repository map

```
ski-agent-catalog/
├── README.md               this file
├── CLAUDE.md               project rules for Claude Code
├── server.py               MCP server for Claude (stdio or Streamable HTTP) and the landing page at /
├── Dockerfile              image for the hosted connector (real listings only)
├── render.yaml             Render Blueprint (free Docker web service)
├── ski_catalog/
│   ├── enrich.py           free text -> structured record
│   ├── catalog.py          SQLite catalog, search, category pages
│   ├── build.py            python -m ski_catalog.build [--real]
│   └── sources/            one adapter per source (evo.py, sidelineswap.py)
├── data/
│   ├── raw_listings.json       30 development listings (synthetic)
│   ├── gold_labels.json        hand labels for them
│   ├── heldout_listings.json   15 held-out listings (synthetic)
│   ├── heldout_gold.json       hand labels for them
│   ├── real_listings_evo.json  14 real listings from evo.com (development)
│   ├── real_gold_evo.json      hand labels for them
│   ├── real_listings_sidelineswap.json  13 real listings from SidelineSwap (test, scored once; now development)
│   ├── real_gold_sidelineswap.json      labels for them
│   ├── real_listings_sidelineswap_dec17.json  75 more SidelineSwap listings (Dec 17, in the catalog)
│   ├── real_listings_sidelineswap2.json  25 SidelineSwap listings, the test set scored once on Dec 17 (97%); now served
│   ├── real_listings_sidelineswap_dec17b.json  900 more SidelineSwap listings (Dec 17)
│   └── real_listings_sidelineswap3.json  100 SidelineSwap listings frozen as the next test set (not yet scored, not served)
├── evals/
│   ├── buyer_queries.json  15 buyer requests
│   ├── run_evals.py        evaluation script
│   ├── test_set_scores.json  the one-time test-set score
│   ├── check_test_set.py   validates a test set without showing it
│   ├── label_test_set.py   terminal labelling helper
│   ├── agent_tasks.md      Phase 4 sheet: buyer requests with vs without the connector, and how to run them
│   ├── agent_task_filters.json  the catalog search each Phase 4 request stands for
│   ├── answer_key.py       writes agent_answer_key.md: what the catalog really holds per request
│   ├── summarize_agent_tasks.py  checks and totals the scored Phase 4 runs
│   ├── agent_runs/         saved assistant answers, one file per run
│   └── eval_report.md      latest results
├── tests/                  198 automated tests
└── docs/
    ├── hours_log.csv           45-hour log
    ├── hours_log.xlsx          the same log in Excel, with totals by task (formulas)
    ├── export_hours_xlsx.py    regenerates hours_log.xlsx from the CSV
    ├── test_sets.md            frozen test sets: hashes, condition mapping, how labelled
    ├── new_test_set.md         how to collect and label a new test set
    ├── CLAUDE_CODE_BRIEF.md    build brief for the hosted connector
    └── images/                 screenshots (Lovable prototype, landing page)
```
