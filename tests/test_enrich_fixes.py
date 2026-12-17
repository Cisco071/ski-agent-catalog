"""Phase 1 extraction fixes, each reproduced first as a failing test.

Texts come from the evo development set or are made up; none are copied from the
held-out or SidelineSwap test sets."""
import pytest

from ski_catalog.enrich import enrich


def e(text, **raw):
    return enrich({"id": "T", "text": text, "price_usd": 100, "location": "x", "status": "available", **raw})


# 1. "Ski Bindings" in a name means bindings, not skis.
def test_ski_bindings_are_bindings():
    assert e("Salomon Strive 14 GW Ski Bindings - Used | 100 mm | Damaged Packaging")["category"] == "bindings"


@pytest.mark.parametrize("text", [
    "Völkl Deacon 7.4 Skis + FDT 10 Demo Ski Bindings 2020 - Used | 149 cm | Standard",
    "Atomic Bent 100 skis 180cm, Marker Griffon bindings included",
])
def test_skis_sold_with_bindings_stay_skis(text):
    assert e(text)["category"] == "skis"


# 2. A width in mm on bindings is the brake width, not a ski waist width.
def test_binding_width_is_brake_width():
    r = e("Atomic Strive 12 GW Ski Bindings 2027 - Used | 90 mm | Premium")
    assert r["waist_mm"] is None and r["style"] is None
    assert r["brake_width_mm"] == 90
    assert any("90 mm brake" in f["a"] for f in r["faqs"] if f["q"] == "What size is it?")


def test_ski_waist_is_still_a_waist():
    r = e("salomon qst 98 171 cm good condition")
    assert r["waist_mm"] == 98 and r["brake_width_mm"] is None


# 3. A standalone "W" after the model name means women's.
@pytest.mark.parametrize("text,gender", [
    ("K2 Mindbender 90 C W Skis + Marker Squire 10 Demo Ski Bindings 2025 - Used | 148 cm | Value", "womens"),
    ("Nordica Cruise 95 W Ski Boots - Used | 24.5 | Standard", "womens"),
    ("Salomon Strive 14 GW Ski Bindings - Used | 100 mm | Standard", "unisex"),
    ("Rossignol Experience 86 skis w/ bindings 170cm", "unisex"),
    ("Rossignol Experience 86 skis W/ bindings 170cm", "unisex"),
])
def test_w_suffix_means_womens(text, gender):
    assert e(text)["gender"] == gender


# 4. Missing brands.
@pytest.mark.parametrize("text,brand", [
    ("Dalbello Veloce 85 Ski Boots - Women's 2024 - Used | 27.5 | Value", "Dalbello"),
    ("Faction Dancer 2 skis 182cm", "Faction"),
    ("POC Fornix helmet size L", "POC"),
    ("Tyrolia Protector 13 ski bindings", "Tyrolia"),
    ("Arc'teryx Rush shell jacket mens L", "Arc'teryx"),
    ("Arc’teryx Sentinel jacket womens S", "Arc'teryx"),
    ("Scarpa Maestrale RS touring ski boots 27.5", "Scarpa"),
    ("Dynafit Hoji Pro Tour ski boots 26.5", "Dynafit"),
    ("Season Kin snowboard 155cm", "Season"),
    ("Lib Tech T.Rice Pro snowboard 157cm", "Lib Tech"),
    ("Lib-Tech Skate Banana snowboard 156cm", "Lib Tech"),
    ("GNU Riders Choice snowboard 158cm", "GNU"),
    ("Jones Mountain Twin snowboard 157cm", "Jones"),
    ("Capita DOA snowboard 156cm", "CAPiTA"),
    ("Union Force snowboard bindings L", "Union"),
])
def test_new_brands(text, brand):
    assert e(text)["brand"] == brand


@pytest.mark.parametrize("text", [
    "Skis 170cm used one season, good",
    "Twin tip skis 165cm - Used 1 Season",
    "Skis 160cm, bought last season, like new",
])
def test_the_word_season_is_not_a_brand(text):
    assert e(text)["brand"] is None


# 5. Snowboard boots and snowboard bindings are their own categories.
@pytest.mark.parametrize("text,category", [
    ("Burton Photon snowboard boots size 9", "snowboard boots"),
    ("Union Force snowboard bindings L", "snowboard bindings"),
    ("Union Strata bindings size M", "snowboard bindings"),
    ("Burton Custom snowboard 158cm", "snowboards"),
    ("Look Pivot 15 bindings", "bindings"),
    ("Tecnica Mach1 ski boots mondo 26.5", "ski boots"),
])
def test_snowboard_categories(text, category):
    assert e(text)["category"] == category


def test_snowboard_gear_gets_its_own_page_and_title():
    r = e("Burton Photon snowboard boots size 9")
    assert r["category_page"] == "/c/snowboard-boots"
    assert "Snowboard Boots" in r["title"]
    assert r["boot_size_mondo"] is None
