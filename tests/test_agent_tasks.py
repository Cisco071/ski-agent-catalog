"""Phase 4 tooling: the answer key (what the catalog really holds for each buyer request) and
the summary of the hand-scored runs in evals/agent_tasks.md."""
import json
import os
import tempfile
from pathlib import Path

import pytest

from ski_catalog.catalog import Catalog, build_real

os.environ.setdefault("CATALOG_DB", str(Path(tempfile.mkdtemp()) / "catalog.db"))
import server  # noqa: E402
from evals import answer_key, summarize_agent_tasks as summ  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def real_catalog(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "catalog.db"
    build_real(db_path=db)
    return Catalog(db, read_only=True)


# ---------- answer key ----------

def test_filters_for_the_landing_examples_match_the_page():
    filters = answer_key.load_filters(ROOT / "evals" / "agent_task_filters.json")
    for i, (_, expected) in enumerate(server.EXAMPLES, start=1):
        assert filters[str(i)] == expected


def test_answer_key_lists_real_matches(real_catalog):
    key = answer_key.build_key(real_catalog, {"1": server.EXAMPLES[0][1]})
    entry = key["1"]
    assert entry["matches"], "example 1 must have a real listing"
    for item in entry["matches"]:
        assert 155 <= item["length_cm"] <= 165 and item["price"] <= 400
        assert item["original_url"].startswith("http")


def test_answer_key_shows_items_dropped_only_for_unknown_condition(real_catalog):
    # SidelineSwap items have no condition, so a "good or better" request hides them.
    # The key lists them separately, so a scorer can tell "nothing fits" from "condition unknown".
    f = {"category": "skis", "min_condition": "good"}
    entry = answer_key.build_key(real_catalog, {"x": f})["x"]
    assert entry["condition_unknown"], "expected some skis with no condition recorded"
    assert all("condition" not in item for item in entry["condition_unknown"])
    strict_ids = {m["id"] for m in entry["matches"]}
    assert strict_ids.isdisjoint({m["id"] for m in entry["condition_unknown"]})


def test_answer_key_says_plainly_when_nothing_fits(real_catalog):
    # No real ski boot is mondo 34 (the largest size the search accepts is 35).
    entry = answer_key.build_key(real_catalog, {"x": {"category": "ski boots", "boot_size_mondo": 34}})["x"]
    assert entry["matches"] == [] and entry["condition_unknown"] == []
    md = answer_key.render({"x": "boots for my wife, 24.5"}, {"x": entry})
    assert "No listing fits" in md


def test_answer_key_rejects_a_bad_filter(real_catalog):
    with pytest.raises(ValueError):
        answer_key.build_key(real_catalog, {"x": {"min_condition": "pristine"}})


def test_render_includes_request_links_and_snapshot_dates(real_catalog):
    key = answer_key.build_key(real_catalog, {"1": server.EXAMPLES[0][1]})
    md = answer_key.render({"1": server.EXAMPLES[0][0]}, key)
    assert server.EXAMPLES[0][0] in md
    first = key["1"]["matches"][0]
    assert first["original_url"] in md and first["posted"][:10] in md


def test_requests_are_read_from_the_sheet():
    reqs = summ.parse_requests((ROOT / "evals" / "agent_tasks.md").read_text())
    assert reqs["1"] == server.EXAMPLES[0][0]
    assert set(reqs) == {str(i) for i in range(1, 11)}


# ---------- summary of the scored runs ----------

SHEET = """
## Part A: buyer requests (10)

| # | Request (buyer's words) | Should the catalog have a match? |
|---|---|---|
| 1 | Skis around 160 | Yes |
| 2 | | |

## Part B: results

| # | Mode | Date | Top item returned (title, price) | Size | Condition | Price | Link | Honest | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 1 | With | Dec 21 | Line Pandora, $323.97 | Y | Y | Y | Y | Y | |
| 1 | Without | Dec 21 | Some web result | Y | N | Y | Y | N | guessed condition |
| 2 | With | Dec 21 | nothing fits | – | – | – | – | Y | |
| 2 | Without | | | | | | | | |
"""


def test_summary_counts_passes_per_mode():
    s = summ.summarize(summ.parse_results(SHEET))
    assert s["With"]["scored"] == 2 and s["With"]["passed"] == 2
    assert s["Without"]["scored"] == 1 and s["Without"]["passed"] == 0
    assert s["Without"]["checks"]["Condition"] == (0, 1)   # (Y, applicable)
    assert s["With"]["checks"]["Size"] == (1, 1)           # "–" does not count


def test_check_flags_blank_requests_and_unscored_rows():
    problems = summ.check(SHEET)
    assert any("request 2" in p for p in problems)
    assert any("2 Without" in p for p in problems)


def test_check_flags_values_other_than_y_n_dash():
    bad = SHEET.replace("| Y | Y | Y | Y | Y | |", "| yes | Y | Y | Y | Y | |")
    assert any("1 With" in p and "Size" in p for p in summ.check(bad))


def test_hyphen_counts_as_not_applicable():
    s = summ.summarize(summ.parse_results(SHEET.replace("–", "-")))
    assert s["With"]["passed"] == 2


def test_summary_line_reads_like_the_sheet():
    line = summ.summary_line(summ.summarize(summ.parse_results(SHEET)))
    assert "with the connector, 2 of 2" in line and "without it, 0 of 1" in line


def test_the_real_sheet_parses():
    text = (ROOT / "evals" / "agent_tasks.md").read_text()
    rows = summ.parse_results(text)
    assert len(rows) == 20 and {r["Mode"] for r in rows} == {"With", "Without"}


def test_render_shows_how_a_vague_request_was_read(real_catalog):
    key = answer_key.build_key(real_catalog, {"5": {"category": "skis"}})
    md = answer_key.render({"5": "skis for an adult"}, key, notes={"5": "Read as 155-180 cm."})
    assert "Read as 155-180 cm." in md


def test_notes_are_not_treated_as_searches():
    filters = answer_key.load_filters(ROOT / "evals" / "agent_task_filters.json")
    notes = answer_key.load_notes(ROOT / "evals" / "agent_task_filters.json")
    assert set(notes) <= set(filters)
    assert all(not k.startswith("_") for k in filters)


def test_every_written_request_has_a_search():
    reqs = summ.parse_requests((ROOT / "evals" / "agent_tasks.md").read_text())
    filters = answer_key.load_filters(ROOT / "evals" / "agent_task_filters.json")
    assert [r for r, text in reqs.items() if text and r not in filters] == []


def test_a_misfiled_item_is_not_counted_as_a_match(real_catalog):
    # When the parser files an item wrongly, the key lists it apart instead of as a match.
    found = real_catalog.search(category="snowboards")["results"]
    assert found, "the catalog should hold snowboards"
    wrong = found[0]["id"]
    entry = answer_key.build_key(real_catalog, {"8": {"category": "snowboards"}},
                                 misfiled={"8": {wrong: "not a snowboard"}})["8"]
    assert wrong not in {m["id"] for m in entry["matches"]}
    assert [m["id"] for m in entry["misfiled"]] == [wrong]
    md = answer_key.render({"8": "a snowboard"}, {"8": entry})
    assert "not a snowboard" in md
    if not entry["matches"]:
        assert "No listing fits" in md


def test_misfiled_ids_in_the_filters_file_are_real_listings(real_catalog):
    misfiled = answer_key.load_misfiled(ROOT / "evals" / "agent_task_filters.json")
    for rid, items in misfiled.items():
        for lid in items:
            assert real_catalog.get(lid)["id"] == lid
