# Secondhand Ski Agent Catalog

**MBA 293 Applied Agentic AI Independent Study, Fall B 2026** (Oct 26 – Dec 18)
Jose Francisco Martinez · Faculty sponsor: Prof. Alexandre Mas · 1 unit (45 hours)

A niche product catalog that AI agents query directly instead of browsing the web, starting with secondhand ski gear. It turns messy free-text listings ("salomon qst 98 171 cm good condition") into structured, agent-readable records and exposes them to Claude through an MCP server.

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

**Scope history.** On November 3 we proposed a layer that lets AI agents find each other and exchange work with a verifiable record of what each side authorized; Prof. Mas confirmed it was in scope. The research below narrowed it to the first piece an agent needs before any transaction: finding trustworthy, structured information about what is for sale, starting with one niche.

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
| Dec 9 | Interview | Frequent online shopper and seller | *Notes pending.* |
| *add date* | Mystery shopping (1 h) | Staff at a store that sells used ski equipment | How used gear is priced, described and sold in person. *Add 2–3 takeaways.* |
| Dec 2, 9, 16 | Weekly team meetings (1 h each) | Team continuing the project in AI Entrepreneurship, Spring 2027 | Scope, design and next steps. |

Interviews were tracked in the team's interview tracker, with notes recorded in Granola. One more interview (a Haas classmate) is awaiting a reply.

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
| Enrichment | `ski_catalog/enrich.py` | Extracts brand, model, category, length, waist width, boot size, condition, gender and year from free text; builds a title, FAQs and a stable category page; lists missing fields and questions for the seller. |
| Catalog | `ski_catalog/catalog.py` | SQLite with full-text search and structured filters (size, budget, minimum condition, gender). Sold items are hidden from search and redirect to their category page. |
| MCP server | `server.py` | Four tools for Claude: `search_catalog`, `get_listing`, `browse_category`, `list_category_pages`. Its instructions tell Claude to turn a request into filters and quote price, condition and pickup location. |
| Evaluation | `evals/run_evals.py` | Scores enrichment and search against hand labels; writes `evals/eval_report.md`. |
| Tests | `tests/` | 10 automated tests, including one that starts the server over MCP the way Claude Desktop does. |

**Course foundations applied (MBA 290T)**

- *Agent tools and permissions:* the catalog is reached only through narrow, read-only MCP tools with typed arguments.
- *LLM behavior and retrieval:* structured fields and filters give the model reliable facts to quote instead of free text to interpret.
- *Evaluation:* hand-labelled answers, a held-out set written after the rules were frozen, precision and recall per buyer request.
- *Traceability:* each record keeps the seller's original text, its missing fields and its source.
- *Workflow design:* a cheap deterministic first pass, with seller follow-up for gaps, before any more expensive model call.

**Data.** The development and held-out listings in `data/` are synthetic examples written for this project, modelled on typical marketplace posts. `data/real_listings_evo.json` holds 14 real listings copied by hand from evo.com's public used ski gear pages on 2026-12-16 (product name, size, condition grade, price and link only). No personal seller data is stored. The project was built with Claude as a coding assistant.

## 4. Run it

```bash
pip install -r requirements.txt
python -m ski_catalog.build      # builds catalog.db from data/raw_listings.json
python -m pytest                 # 10 tests
python evals/run_evals.py        # writes evals/eval_report.md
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

## 5. Evaluation results

On listings it had never seen, the catalog extracted 87% of fields correctly, and searches returned the right items with 89% precision and 76% recall. On 14 real listings from evo.com, scored with the rules unchanged, it got 80% of fields right. Full detail in `evals/eval_report.md`.

| Test | Result |
|---|---|
| Enrichment accuracy, 15 held-out listings (written after the rules were frozen) | 91 of 105 fields correct (87%) |
| Enrichment accuracy, 14 real listings from evo.com (rules unchanged) | 78 of 98 fields correct (80%) |
| Enrichment accuracy, 30 development listings (rules written against these, so optimistic) | 210 of 210 fields correct |
| Search on held-out listings, 8 buyer requests | 89% precision, 76% recall |
| Search on development listings, 15 buyer requests | 100% precision and recall |
| Agent-readable fields per listing, before and after enrichment | 0% before (only price, location and status are fields), 68% after |
| Sold items that return a live category page instead of a dead link | 2 of 2 |
| Automated tests | 10 of 10 pass |

Every missed search result traces back to an enrichment error. For example, two pairs of skis listed "with bindings" were filed as bindings, so a search for skis missed them.

The real listings exposed a gap the synthetic ones could not: retailers grade condition on their own scale (evo: Premium, Standard Plus, Standard, Value), so condition was missed on all 14. Each source needs a small adapter that maps its fields to the catalog's; this is the first task in the build brief (`docs/CLAUDE_CODE_BRIEF.md`).

## 6. Hours report

The 45-hour requirement is tracked in the hours log (`docs/hours_log.csv`, also kept as a shared spreadsheet). **11 hours are logged so far**, counting each interview as 1 hour; rows marked *add* still need the real time spent.

| Date | Activity | Task | Hours |
|---|---|---|---|
| 2026-10-23 | Reviewed the study plan template; submitted the independent study request | Project selection and problem definition | *add* |
| 2026-11-03 | Scoped the agent-to-agent idea with a classmate (co-builder); sent scope to Prof. Mas | Project selection and problem definition | *add* |
| 2026-11-12 | AI Entrepreneurship Meetup and Founder Matching: discussed the idea with peers who may join the class and team | Project selection and problem definition | 2 |
| Week before Thanksgiving | Problem definition: tried, over several attempts, to get AI agents to find secondhand ski gear; they could not | Project selection and problem definition | 2 |
| 2026-12-01 | Interview: Haas MBA classmate | Research and project design | 1 |
| 2026-12-02 | Weekly team meeting | Research and project design | 1 |
| 2026-12-09 | Interview: e-commerce product team lead | Research and project design | 1 |
| 2026-12-09 | Interview: frequent online shopper and seller | Research and project design | 1 |
| 2026-12-09 | Weekly team meeting | Research and project design | 1 |
| *add date* | Mystery shopping at a used ski equipment store | Research and project design | 1 |
| 2026-12-16 | Weekly team meeting | Research and project design | 1 |
| 2026-12-16 | Narrowed scope to secondhand ski gear; defined fields and success criteria | Project selection and problem definition | *add* |
| 2026-12-16 | Built enrichment, catalog and MCP server (with Claude as coding assistant) | Implementation | *add* |
| 2026-12-16 | Wrote tests and evaluation; reviewed held-out errors | Testing, evaluation and iteration | *add* |
| 2026-12-17 | Wrote the delivery note, README and hours log | Documentation, hour log and submission | *add* |
| | **Logged so far** | | **11** |

**Plan vs logged**

| Task | Planned | Logged so far |
|---|---|---|
| Project selection and problem definition | 4 | 4 |
| Research and project design | 6 | 7 |
| Implementation | 20 | 0 |
| Testing, evaluation and iteration | 10 | 0 |
| Documentation, hour log and submission | 5 | 0 |
| **Total** | **45** | **11** |

## 7. Limitations and next steps

**Limitations**

- Rule-based extraction misses brands and models it does not know (Faction, POC, Tyrolia, Arc'teryx in the held-out set) and slang conditions such as "beat up" or "ok condition".
- Skis listed "with bindings" can be filed as bindings, and snowboard boots as snowboards.
- Retailer condition grades (evo: Premium, Standard, Value) are not yet understood; "Ski Bindings" is misfiled as skis; the "W" suffix for women's models is missed.
- Mostly synthetic data plus 14 real listings; no photos, no live marketplace feed, no payments or seller identity yet.
- Runs locally only; not yet hosted as a public connector that other Claude users can add.

**Next steps**

The build brief for Claude Code (`docs/CLAUDE_CODE_BRIEF.md`, with project rules in `CLAUDE.md`) covers the next phases: fix the bugs found on real listings, add source adapters, serve the catalog as a hosted MCP connector that any Claude user can add by URL, and compare Claude's answers with and without the connector. Continuing in AI Entrepreneurship, Spring 2027:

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
├── server.py               MCP server for Claude
├── ski_catalog/
│   ├── enrich.py           free text -> structured record
│   ├── catalog.py          SQLite catalog, search, category pages
│   └── build.py            python -m ski_catalog.build
├── data/
│   ├── raw_listings.json       30 development listings (synthetic)
│   ├── gold_labels.json        hand labels for them
│   ├── heldout_listings.json   15 held-out listings (synthetic)
│   ├── heldout_gold.json       hand labels for them
│   ├── real_listings_evo.json  14 real listings from evo.com
│   └── real_gold_evo.json      hand labels for them
├── evals/
│   ├── buyer_queries.json  15 buyer requests
│   ├── run_evals.py        evaluation script
│   └── eval_report.md      latest results
├── tests/                  10 automated tests
└── docs/
    ├── hours_log.csv           45-hour log
    └── CLAUDE_CODE_BRIEF.md    build brief for the hosted connector
```
