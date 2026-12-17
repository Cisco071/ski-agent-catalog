"""The seller's own condition label (SidelineSwap: New or Used) reaches the assistant.

A "Used" item has no grade on the catalog's scale, so condition stays empty, but search
results and the condition answer say the seller marked it Used rather than nothing at all."""
import tempfile
from pathlib import Path

import server
from ski_catalog.catalog import Catalog, build_real
from ski_catalog.enrich import enrich

SS = "https://sidelineswap.com/gear/skiing/ski-helmets/1-anon-blue-medium-highwire-helmet-used"


def ss(text, url=SS):
    return enrich({"id": "T", "text": text, "price_usd": 35, "location": "sidelineswap.com (ships)",
                   "status": "available", "original_url": url, "source": "sidelineswap.com"})


def answer(rec):
    return next(f["a"] for f in rec["faqs"] if f["q"] == "What condition is it in?")


def test_used_without_grade_says_marked_used():
    r = ss("Blue Medium Anon HIGHWIRE Helmet (Used) | Medium | Used")
    assert r["condition"] is None and r["source_condition"] == "Used"
    a = answer(r)
    assert "Used" in a and "no grade" in a


def test_graded_condition_answer_is_unchanged():
    r = ss("Giro helmet, excellent condition | Medium | Used")
    assert r["condition"] == "excellent"
    assert answer(r).startswith("Seller describes it as excellent")


def test_no_source_label_keeps_the_old_answer():
    r = enrich({"id": "T", "text": "K2 skis 170cm", "price_usd": 100, "location": "x", "status": "available"})
    assert answer(r) == "The seller has not described the condition yet."


def test_search_results_show_the_source_condition():
    db = Path(tempfile.mkdtemp()) / "c.db"
    build_real(db_path=db)
    cat = Catalog(db, read_only=True)
    res = cat.search(category="helmets", limit=25)["results"] + cat.search(query="used", limit=25)["results"]
    ss_results = [r for r in res if r.get("source") == "sidelineswap.com"]
    # Every SidelineSwap result says New or Used, graded or not.
    assert ss_results and all(r.get("source_condition") in ("New", "Used") for r in ss_results)
    assert any(r["source_condition"] == "Used" and "condition" not in r for r in ss_results)


def test_instructions_explain_source_condition():
    assert "source_condition" in server.INSTRUCTIONS
