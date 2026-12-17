import json
from pathlib import Path

import pytest

from ski_catalog.catalog import Catalog, build
from ski_catalog.enrich import enrich

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def cat(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "catalog.db"
    build(db_path=db)
    return Catalog(db)


def test_free_text_becomes_structured_record():
    rec = enrich({"id": "T1", "text": "salomon qst 98 171 cm good condition 2023 model",
                  "price_usd": 320, "location": "Berkeley, CA", "status": "available"})
    assert rec["brand"] == "Salomon" and rec["category"] == "skis"
    assert rec["length_cm"] == 171 and rec["waist_mm"] == 98 and rec["year"] == 2023
    assert rec["condition"] == "good" and rec["availability"] == "in_stock"
    assert rec["category_page"] == "/c/skis/170-179cm/all-mountain"


def test_vague_listing_asks_seller_for_missing_fields():
    rec = enrich({"id": "T2", "text": "Brown skis, old, decent", "price_usd": 40,
                  "location": "Sacramento, CA", "status": "available"})
    assert rec["brand"] is None
    assert "What brand is it?" in rec["seller_prompts"]
    assert rec["completeness"] < 0.5


def test_every_record_has_faqs_and_a_category_page():
    for raw in json.loads((ROOT / "data" / "raw_listings.json").read_text()):
        rec = enrich(raw)
        assert rec["faqs"] and rec["category_page"].startswith("/c/")


def test_search_filters_by_size_budget_and_style(cat):
    ids = {r["id"] for r in cat.search(category="skis", min_length_cm=170, max_length_cm=180,
                                       min_waist_mm=90, max_waist_mm=104, max_price=400)["results"]}
    assert ids == {"L001", "L002", "L015", "L022"}


def test_search_hides_sold_items_by_default(cat):
    ids = {r["id"] for r in cat.search(category="snowboards")["results"]}
    assert "L007" not in ids
    ids = {r["id"] for r in cat.search(category="snowboards", include_sold=True)["results"]}
    assert "L007" in ids


def test_minimum_condition(cat):
    conds = {r["condition"] for r in cat.search(category="skis", min_condition="excellent")["results"]}
    assert conds <= {"new", "like new", "excellent"}


def test_sold_listing_redirects_to_stable_page(cat):
    res = cat.get("L023")
    assert res["availability"] == "out_of_stock"
    assert res["redirect_to"] == "/c/helmets"
    assert [a["id"] for a in res["alternatives"]] == ["L006"]


def test_empty_category_page_falls_back_to_parent(cat):
    page = cat.category_page("/c/skis/190-199cm/freeride")
    assert page["count"] > 0 and "parent" in page.get("note", "")


def test_keyword_search(cat):
    assert [r["id"] for r in cat.search(query="Mantra")["results"]] == ["L005"]
