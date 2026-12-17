"""Fixes for errors found in the Phase 4 runs and on the development listings.

Each was written as a failing test first. Texts come from development data (evo, the 13
SidelineSwap listings scored in Phase 1, and the 75 SidelineSwap listings in the catalog)
or are made up; none come from the frozen SidelineSwap test set 2."""
import pytest

from ski_catalog.enrich import enrich


def e(text, url=None, **raw):
    raw = {"id": "T", "text": text, "price_usd": 100, "location": "x", "status": "available", **raw}
    if url:
        raw.update(original_url=url, source="sidelineswap.com")
    return enrich(raw)


def faq(rec, q):
    return next(f["a"] for f in rec["faqs"] if f["q"] == q)


# A binding's boot-sole range ("296-324mm") is not the ski's waist (S015, Phase 4 run 3).
def test_binding_range_is_not_waist():
    r = e("Elan M series twin tip freestyle 135cm ski, Tyrolia binding range: 296-324mm, 72 waist | 135 cm | Used")
    assert r["waist_mm"] == 72 and r["length_cm"] == 135


def test_plain_range_in_mm_is_skipped():
    assert e("K2 skis 170cm, binding fits 280-330mm soles")["waist_mm"] is None


# SidelineSwap's size bucket "More than 56in (140cm)" is a lower bound, not the size (Phase 4 run 6).
def test_size_bucket_is_not_the_length():
    r = e("New Rossignol FT-600 155 | More than 56in (140cm) | New",
          url="https://sidelineswap.com/gear/skiing/poles/1-rossignol-new-ft-600-155")
    assert r["length_cm"] == 155


# "Jr" means a kids' item (S012, E012, S051; known weakness).
@pytest.mark.parametrize("text", [
    "Blue Medium Smith Prospect Jr Helmet (Used) | Medium | Used",
    "Tecnica Mach1 Jr Ski Boots 2027 | 20.5",
    "SALE - Smith Zoom Jr. Winter Sports Helmet, Youth/Small",
])
def test_jr_means_kids(text):
    assert e(text)["gender"] == "kids"


# "Are bindings included?" (Phase 4 run 10: S004 and E002).
def test_without_bindings_says_no():
    r = e("2023 Blizzard Cochise Team 160 cm Skis Without Bindings (New) | 160 cm | New")
    assert faq(r, "Are bindings included?").startswith("No")


@pytest.mark.parametrize("text", [
    "Völkl Flair 7.2 Skis + vMotion 10 GW Bindings - Women's 2025 - Used | 137 cm | Standard",
    "Atomic Redster skis and bindings, 160cm",
    "Dynastar 165 cm Max L Skis with Bindings (Used)",
])
def test_skis_plus_bindings_says_yes(text):
    assert faq(e(text), "Are bindings included?").startswith("Yes")


def test_bindings_not_mentioned_is_not_stated():
    assert faq(e("Line Pandora 92 Skis 2026 - Used | 161 cm | Premium"), "Are bindings included?").startswith("Not stated")


# "Custom Shell" in a boot name is not outerwear; a shell jacket still is (S003; known weakness).
def test_custom_shell_boots_are_boots():
    assert e("Salomon X3-CS Custom Shell Energyzer 100 Ski Boots - Mondo 25.5 Used")["category"] == "ski boots"


def test_shell_jacket_is_outerwear():
    assert e("Patagonia Powder Bowl shell, men's large")["category"] == "outerwear"


# "Snowboard or ski Goggles" are goggles; a snowboard helmet is a helmet (S007; known weakness).
@pytest.mark.parametrize("text,category", [
    ("New LG HEAD contex Snowboard or ski Goggles Large adult goggle", "goggles"),
    ("Giro snowboard helmet, size M", "helmets"),
    ("Burton Custom snowboard 158 cm", "snowboards"),
    ("Burton Moto snowboard boots size 10", "snowboard boots"),
])
def test_goggles_and_helmets_before_snowboards(text, category):
    assert e(text)["category"] == category


# Brands seen without a brand in the development listings (known weakness).
@pytest.mark.parametrize("text,brand", [
    ("New replacement Full Tilt Evolution Ascendant Grip Walk Outsoles", "Full Tilt"),
    ("40in (100cm) Scott Ski Poles (Used)", "Scott"),
    ("Youth Size 5 Obermeyer Ski Pants (Used)", "Obermeyer"),
    ("Blue Medium Anon HIGHWIRE Helmet (Used)", "Anon"),
    ("Whitewood 424NNN Country Ski Boots", "Whitewood"),
    ("Adult Size L BERN WESTON LITE Ski & Snowboard Helmet", "Bern"),
    ("SALE - NEW - Bolle Winter Sports Helmet, XS", "Bolle"),
    ("UVEX ONYX Supravision Ski Goggles", "Uvex"),
    ("Red Unisex Adult Large Spyder Jacket (Used)", "Spyder"),
    ("Women's Adult Medium Columbia Ski Pants (Used)", "Columbia"),
    ("Black Men's Adult Large Flylow Ski Pants (New)", "Flylow"),
    ("50in (125cm) Kerma Laser Ski Poles (Used)", "Kerma"),
    ("Used 52in (130cm) Exel Telemark Ski Poles", "Exel"),
    ("Arbor Mystic Snowboard All Mountain 150 cm", "Arbor"),
    ("Bataleon, Evil Twin, Snowboard With Bindings", "Bataleon"),
])
def test_more_brands(text, brand):
    assert e(text)["brand"] == brand


def test_scott_is_not_read_inside_other_words():
    assert e("Prescott ski poles 120cm")["brand"] is None


# Slang conditions (known weakness).
@pytest.mark.parametrize("text,condition", [
    ("K2 skis 170cm, pretty beat up but ski fine", "worn"),
    ("Salomon boots mondo 27, ok condition", "fair"),
    ("Rossignol skis 150cm in OK shape", "fair"),
])
def test_slang_conditions(text, condition):
    assert e(text)["condition"] == condition


# "Size 12.5 / Mondo 18.5": the mondo size wins over a US size given first (found on the 900 Dec 17 listings).
@pytest.mark.parametrize("text,mondo", [
    ("Rossignol Comp J3 Kids Ski Boots - Size 12.5 / Mondo 18.5 Used | Mondo 18 & 18.5 | Used", 18.5),
    ("Salomon T1 Kids Ski Boots - Size 11 / Mondo 17 Used | Mondo 17 & 17.5 | Used", 17.0),
    ("Salomon X3-CS Custom Shell Energyzer 100 Ski Boots - Size 7.5 / Mondo 25.5 Used", 25.5),
    ("Tecnica Ten.2 ski boots size 27", 27.0),
])
def test_mondo_beats_us_size(text, mondo):
    assert e(text)["boot_size_mondo"] == mondo
