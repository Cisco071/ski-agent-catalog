"""The labelling script writes a gold file the checker accepts, and can resume.

Uses made-up listings in a temp folder only; never the real frozen test set."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "evals" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lts = _load("label_test_set")
cts = _load("check_test_set")

FAKE = [
    {"id": "S001", "text": "Zzyzx Phantom 98 Skis | 171 cm | Good", "price_usd": 200, "location": "x",
     "posted": "2026-12-16", "status": "available", "original_url": "https://example.com/1", "source": "sidelineswap.com"},
    {"id": "S002", "text": "Zzyzx Glide Boots W | 25.5 | Fair", "price_usd": 90, "location": "x",
     "posted": "2026-12-16", "status": "available", "original_url": "https://example.com/2", "source": "sidelineswap.com"},
]


def _scripted(answers):
    it = iter(answers)
    return lambda prompt="": next(it)


def test_labels_listings_and_writes_valid_gold(tmp_path):
    lp, gp = tmp_path / "l.json", tmp_path / "g.json"
    lp.write_text(json.dumps(FAKE))
    answers = [
        "Good", "good", "Fair", "fair", "",          # condition mapping, blank label ends it
        # S001: brand, category (skis = 1), length, waist, condition, gender (blank = unisex), confirm
        "Zzyzx", "1", "171", "98", "good", "", "y",
        # S002: brand, category by name, mondo, bad condition then a valid one, gender womens, confirm
        "Zzyzx", "ski boots", "25.5", "meh", "fair", "womens", "y",
    ]
    lts.label(lp, gp, ask=_scripted(answers), say=lambda *a: None)
    gold = json.loads(gp.read_text())
    assert cts.check(FAKE, gold) == []
    assert "Good -> good" in gold["_note"] and "Fair -> fair" in gold["_note"]
    assert gold["S001"] == {"brand": "Zzyzx", "category": "skis", "length_cm": 171, "boot_size_mondo": None,
                            "waist_mm": 98, "condition": "good", "gender": "unisex"}
    assert gold["S002"]["category"] == "ski boots" and gold["S002"]["boot_size_mondo"] == 25.5
    assert gold["S002"]["length_cm"] is None and gold["S002"]["waist_mm"] is None
    assert gold["S002"]["gender"] == "womens"


def test_resumes_where_it_left_off(tmp_path):
    lp, gp = tmp_path / "l.json", tmp_path / "g.json"
    lp.write_text(json.dumps(FAKE))
    gp.write_text(json.dumps({"_note": "mapping done", "S001": {
        "brand": "Zzyzx", "category": "skis", "length_cm": 171, "boot_size_mondo": None,
        "waist_mm": 98, "condition": "good", "gender": "unisex"}}))
    # Only S002 is asked; the existing note is kept. First answer "n" at the confirm redoes the item.
    answers = ["Zzyzx", "2", "25.5", "fair", "", "n",
               "Zzyzx", "2", "25.5", "fair", "3", "y"]
    lts.label(lp, gp, ask=_scripted(answers), say=lambda *a: None)
    gold = json.loads(gp.read_text())
    assert gold["_note"] == "mapping done"
    assert gold["S002"]["gender"] == "womens"
    assert cts.check(FAKE, gold) == []
