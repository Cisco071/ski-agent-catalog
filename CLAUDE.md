# CLAUDE.md: Secondhand Ski Agent Catalog

Context for Claude Code working in this repository. The task list is in `docs/CLAUDE_CODE_BRIEF.md`.

## What this is

A niche product catalog that AI agents query instead of browsing the web, starting with secondhand ski gear. Free-text listings are turned into structured records (`ski_catalog/enrich.py`), stored in SQLite with full-text search (`ski_catalog/catalog.py`), and exposed to Claude as MCP tools (`server.py`). It is a prototype: the long-term product is a vendor-to-agent marketplace where small used-gear vendors enter their own inventory and AI agents search it for buyers, starting with skis and expanding to other sports. It is an MBA 293 independent study (Haas, Prof. Alexandre Mas) that continues in AI Entrepreneurship, Spring 2027.

## Commands

```bash
pip install -r requirements.txt
python -m ski_catalog.build      # rebuild catalog.db (synthetic; --real for the public connector)
TRANSPORT=http python server.py  # remote MCP server at http://localhost:8000/mcp
python -m pytest                 # all tests must pass before any commit
python evals/run_evals.py        # regenerates evals/eval_report.md
```

## Rules

1. **Keep the evaluation honest.** The newest real-listing set is test data. `data/real_*_sidelineswap.json` (Phase 1) and `data/real_*_sidelineswap2.json` (Dec 17) have each been scored once and are now development data, like evo and `data/heldout_*`; the next fixes need a fresh test set, frozen first (see `docs/test_sets.md` and `docs/new_test_set.md`). Never change extraction rules while looking at a test set's errors and then report that set's score as unseen. If you tune on a set, move it to development and collect a fresh test set first. Report development and test scores separately.
2. **Every change ships with a test.** Bug fixes start with a failing test that reproduces the bug.
3. **Data sources.** Do not crawl or scrape websites automatically. Real listings come from (a) small hand-collected snapshots saved in `data/`, (b) a partner's official feed or API, or (c) sellers entering them. Store only product facts (name, size, condition, price, link, source, date collected). Never store seller names, phone numbers, emails or addresses. Always keep `original_url` and `source`.
4. **Read-only by default.** Public MCP tools only read the catalog. Anything that writes (creating or editing listings) needs authentication and is a separate phase.
5. **Secrets** (API keys, tokens) come from environment variables, never from files in the repo.
6. **Keep the README current.** When behavior, setup or results change, update `README.md` and regenerate `evals/eval_report.md`.

## Known weaknesses (from SidelineSwap test set 2, evals/eval_report.md)

- **`data/real_*_sidelineswap3.json` (100 listings, frozen 2026-12-17) is the current test set:** not yet labelled or scored, kept out of the catalog (`UNSCORED_TEST_SETS`). Do not open its listings, and do not glob `data/real_listings_*.json` in a search; check it only with `evals/check_test_set.py sidelineswap3`.

- `data/real_*_sidelineswap2.json` (25 listings) was frozen, labelled blind and scored once on 2026-12-17: 169/175 (97%) at commit `4d18c61`. It is now development data and in the catalog. The next fixes need a new test set, frozen first.
- Unknown brands are still the main miss (Olin, Shred, Red, Casco, Ramy); a fixed brand list does not scale.
- SidelineSwap's "Used" carries no grade, so most of its listings have no condition.
- Kids' items named without an explicit word ("Fun Girl") are read as unisex.
- SidelineSwap labels (sets 1 and 2) were written by a Claude agent and approved by Francisco on 2026-12-17 with no corrections.
