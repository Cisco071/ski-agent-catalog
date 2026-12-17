"""Source adapters map a source's own fields (such as evo's condition grades) to the catalog schema,
and every record says where it came from."""
import json

import pytest

from ski_catalog.catalog import Catalog, build
from ski_catalog.enrich import enrich

EVO_TEXT = "Salomon QST 100 Skis 2026/2027 - Used | 148 cm | {grade}"


def e(text, **raw):
    return enrich({"id": "T", "text": text, "price_usd": 100, "location": "x", "status": "available", **raw})


@pytest.mark.parametrize("grade,condition", [
    ("New Blem", "new"), ("Damaged Packaging", "new"), ("Premium", "like new"),
    ("Standard Plus", "excellent"), ("Standard", "good"), ("Value", "fair"), ("Bargain Bin", "worn"),
])
def test_evo_grades_follow_the_gear_condition_guide(grade, condition):
    r = e(EVO_TEXT.format(grade=grade), source="evo.com")
    assert r["condition"] == condition
    assert r["source_condition"] == grade
    assert r["source"] == "evo.com"


def test_evo_grade_overrides_misleading_free_text():
    # Free text alone reads "Damaged" as fair; evo's guide says Damaged Packaging is new.
    r = e("Tecnica Mach1 Jr Ski Boots - Kids' 2027 - Used | 20.5 | Damaged Packaging", source="evo.com")
    assert r["condition"] == "new"


def test_unknown_evo_grade_falls_back_to_free_text():
    r = e("Salomon QST 100 Skis - Used | 148 cm | excellent shape", source="evo.com")
    assert r["condition"] == "excellent" and r["source_condition"] is None


def test_listing_without_a_source_uses_free_text_rules():
    r = e(EVO_TEXT.format(grade="Premium"))
    assert r["source"] == "seller"
    assert r["condition"] is None and r["source_condition"] is None


def test_source_without_an_adapter_uses_free_text_rules():
    r = e(EVO_TEXT.format(grade="Premium"), source="example.com")
    assert r["source"] == "example.com" and r["condition"] is None


def test_search_results_show_the_source(tmp_path):
    listings = tmp_path / "l.json"
    listings.write_text(json.dumps([
        {"id": "A1", "text": EVO_TEXT.format(grade="Standard"), "price_usd": 200, "location": "evo.com (ships)",
         "posted": "2026-12-16", "status": "available", "original_url": "https://www.evo.com/x", "source": "evo.com"},
    ]))
    build(listings, tmp_path / "c.db")
    res = Catalog(tmp_path / "c.db").search(category="skis")["results"]
    assert res[0]["source"] == "evo.com" and res[0]["condition"] == "good"


def test_bundled_data_files_all_name_their_source():
    from pathlib import Path
    data = Path(__file__).resolve().parent.parent / "data"
    for name, source in [("raw_listings.json", "synthetic"), ("heldout_listings.json", "synthetic"),
                         ("real_listings_evo.json", "evo.com")]:
        assert {r.get("source") for r in json.loads((data / name).read_text())} == {source}, name
