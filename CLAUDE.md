# CLAUDE.md: Secondhand Ski Agent Catalog

Context for Claude Code working in this repository. The task list is in `docs/CLAUDE_CODE_BRIEF.md`.

## What this is

A niche product catalog that AI agents query instead of browsing the web, starting with secondhand ski gear. Free-text listings are turned into structured records (`ski_catalog/enrich.py`), stored in SQLite with full-text search (`ski_catalog/catalog.py`), and exposed to Claude as MCP tools (`server.py`). It is an MBA 293 independent study (Haas, Prof. Alexandre Mas) that continues in AI Entrepreneurship, Spring 2027.

## Commands

```bash
pip install -r requirements.txt
python -m ski_catalog.build      # rebuild catalog.db (synthetic; --real for the public connector)
TRANSPORT=http python server.py  # remote MCP server at http://localhost:8000/mcp
python -m pytest                 # all tests must pass before any commit
python evals/run_evals.py        # regenerates evals/eval_report.md
```

## Rules

1. **Keep the evaluation honest.** The newest real-listing set is test data. As of Phase 1, `data/real_*_sidelineswap.json` has been scored once and is now development data, like evo and `data/heldout_*`; the next fixes need a fresh test set, frozen first (see `docs/test_sets.md` and `docs/new_test_set.md`). Never change extraction rules while looking at a test set's errors and then report that set's score as unseen. If you tune on a set, move it to development and collect a fresh test set first. Report development and test scores separately.
2. **Every change ships with a test.** Bug fixes start with a failing test that reproduces the bug.
3. **Data sources.** Do not crawl or scrape websites automatically. Real listings come from (a) small hand-collected snapshots saved in `data/`, (b) a partner's official feed or API, or (c) sellers entering them. Store only product facts (name, size, condition, price, link, source, date collected). Never store seller names, phone numbers, emails or addresses. Always keep `original_url` and `source`.
4. **Read-only by default.** Public MCP tools only read the catalog. Anything that writes (creating or editing listings) needs authentication and is a separate phase.
5. **Secrets** (API keys, tokens) come from environment variables, never from files in the repo.
6. **Keep the README current.** When behavior, setup or results change, update `README.md` and regenerate `evals/eval_report.md`.

## Known weaknesses (from the SidelineSwap test, evals/eval_report.md)

- evo and SidelineSwap have adapters. SidelineSwap's "Used" carries no grade, so most of its listings have no condition.
- `data/real_*_sidelineswap2.json` (25 listings, frozen 2026-12-17) is the current test set: not yet labelled or scored, kept out of the catalog (`UNSCORED_TEST_SETS`). Do not open its listings; check it only with `evals/check_test_set.py sidelineswap2`.
- Unknown brands are missed (Full Tilt, Scott, Obermeyer, Anon, Whitewood); a fixed brand list does not scale.
- "Custom Shell" in a boot name is read as outerwear; "Snowboard or ski Goggles" is read as a snowboard.
- "Jr" is not read as kids.
- Slang conditions ("beat up", "ok condition") are not understood.
- SidelineSwap labels were written by a Claude agent and are not yet checked by hand.
