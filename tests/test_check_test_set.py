"""The test-set checker must catch bad files without ever printing listing contents."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("check_test_set", ROOT / "evals" / "check_test_set.py")
cts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cts)

SECRET_TEXT = "Zzyzx Phantom 171 Skis | 171 cm | Lightly Worn"


def _listing(**over):
    r = {"id": "R001", "text": SECRET_TEXT, "price_usd": 199.0, "location": "rei.com (ships)",
         "posted": "2026-12-17", "status": "available", "original_url": "https://www.rei.com/used/p/x",
         "source": "rei.com"}
    r.update(over)
    return r


def _gold(**over):
    g = {"brand": "Zzyzx", "category": "skis", "length_cm": 171, "boot_size_mondo": None,
         "waist_mm": None, "condition": "good", "gender": "unisex"}
    g.update(over)
    return g


def test_valid_set_has_no_problems():
    assert cts.check([_listing()], {"_note": "mapping", "R001": _gold()}) == []


def test_reports_bad_values_by_id_and_field_only():
    listings = [_listing(source=""), _listing(id="R002", seller_name="Pat")]
    gold = {"R001": _gold(category="skiis", condition="Lightly Worn"), "R003": _gold()}
    problems = cts.check(listings, gold)
    text = "\n".join(problems)
    for expected in ("R001: source", "R002: seller_name: personal data", "R002: gold label missing",
                     "R003: gold label has no matching listing", "R001: category", "R001: condition",
                     "_note: missing"):
        assert expected in text
    # Never leak listing text or label values into the output.
    for secret in (SECRET_TEXT, "Zzyzx", "Lightly Worn", "skiis", "Pat"):
        assert secret not in text
