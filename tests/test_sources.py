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


# ---------- SidelineSwap ----------
from ski_catalog.enrich import enrich as _enrich  # noqa: E402

SS = "https://sidelineswap.com/gear/"


def _ss(text, path, lid="X001"):
    return {"id": lid, "text": text, "price_usd": 50.0, "location": "sidelineswap.com (ships)", "posted": "2026-12-01",
            "collected": "2026-12-17", "status": "available", "original_url": SS + path, "source": "sidelineswap.com"}


@pytest.mark.parametrize("text, path, category", [
    ("Burton FeelGood Camber 149cm Snowboard | Without Bindings (New) | 149 cm | New",
     "snowboarding/snowboards/1-burton-feelgood", "snowboards"),
    ("Kids Burton Smalls Snowboard | 125 cm | With Bindings | 125 cm | Used",
     "snowboarding/snowboards/2-burton-smalls-used", "snowboards"),
    ("New LG HEAD contex Snowboard or ski Goggles Large adult goggle | Large | New",
     "snowboarding/goggles/3-head-goggles", "goggles"),
    ("Brand New Adult Size L BERN WESTON LITE Ski & Snowboard Helmet | L | New",
     "skiing/ski-helmets/4-bern-weston", "helmets"),
    ("Red Unisex Youth size 6 Ski suit (Used) | Unknown | Used", "skiing/ski-pants-bibs/5-ski-suit-used", "outerwear"),
    ("New Rossignol FT-600 155 | More than 56in (140cm) | New", "skiing/poles/6-rossignol-ft600", "poles"),
    ("Salomon X3-CS Custom Shell Energyzer 100 Ski Boots | 25.5 | Used",
     "skiing/boots/downhill-boots/7-salomon-x3", "ski boots"),
])
def test_sidelineswap_category_comes_from_its_own_taxonomy(text, path, category):
    assert _enrich(_ss(text, path))["category"] == category


def test_sidelineswap_title_follows_the_adapter_category():
    rec = _enrich(_ss("New LG HEAD contex Snowboard or ski Goggles | Large | New", "snowboarding/goggles/3-head"))
    assert "Snowboard" not in rec["title"] and "Goggles" in rec["title"]


def test_sidelineswap_new_field_means_new():
    rec = _enrich(_ss("Burton FeelGood Snowboard | 149 cm | New", "snowboarding/snowboards/1-x"))
    assert rec["condition"] == "new" and rec["source_condition"] == "New"


def test_sidelineswap_used_is_not_guessed_as_a_grade():
    # Decided before labelling (docs/test_sets.md): "Used" alone says nothing about wear.
    rec = _enrich(_ss("Dynastar Max L Skis With Bindings (Used) | 165 cm | Used", "skiing/skis/8-dynastar"))
    assert rec["condition"] is None and rec["source_condition"] == "Used"


def test_sidelineswap_used_keeps_a_grade_the_seller_wrote():
    rec = _enrich(_ss("Spyder Puffer Ladies 6 - EXCELLENT | 6 | Used", "apparel/jackets-coats/9-spyder"))
    assert rec["condition"] == "excellent" and rec["category"] == "outerwear"


def test_sidelineswap_unknown_path_falls_back_to_the_text():
    rec = _enrich(_ss("Whitewood Country Ski Boots | 9.5 | Used", "skiing/cross-country-skiing/10-whitewood"))
    assert rec["category"] == "ski boots"


@pytest.mark.parametrize("text, path, field, value", [
    ("Kids Burton Smalls Snowboard | 125 cm | With Bindings | 125 cm | Used",
     "snowboarding/snowboards/2-burton-smalls-used", "length_cm", 125),
    ("Salomon X3-CS Custom Shell Energyzer 100 Ski Boots - Size 7.5 / Mondo 25.5 Used | Mondo 25 | Used",
     "skiing/boots/downhill-boots/7-salomon-x3", "boot_size_mondo", 25.5),
    ("New Rossignol FT-600 155 | More than 56in (140cm) | New", "skiing/poles/6-rossignol-ft600", "length_cm", 155),  # the size bucket "More than 56in (140cm)" is a bound (Phase 4 run 6)
])
def test_sizes_are_read_for_the_corrected_category(text, path, field, value):
    assert _enrich(_ss(text, path))[field] == value
