"""Phase 2 catalog behaviour: clear errors for bad filters, a read-only connection,
a catalog built from the real listings, and wording that fits shipped retailer listings."""
import sqlite3

import pytest

from ski_catalog.catalog import REAL_LISTING_FILES, Catalog, build, build_real
from ski_catalog.enrich import enrich


@pytest.fixture(scope="module")
def cat(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "catalog.db"
    build(db_path=db)
    return Catalog(db, read_only=True)


@pytest.mark.parametrize("kwargs,words", [
    ({"category": "skiis"}, ["category", "skis", "ski boots"]),
    ({"min_condition": "mint"}, ["min_condition", "like new", "worn"]),
    ({"gender": "female"}, ["gender", "womens", "kids"]),
    ({"max_price": -5}, ["max_price", "0 or more"]),
    ({"min_length_cm": 180, "max_length_cm": 160}, ["min_length_cm", "max_length_cm"]),
    ({"boot_size_mondo": 99}, ["boot_size_mondo", "15", "35"]),
])
def test_bad_filters_raise_clear_errors(cat, kwargs, words):
    with pytest.raises(ValueError) as err:
        cat.search(**kwargs)
    for w in words:
        assert w in str(err.value)


def test_filters_are_case_insensitive(cat):
    assert cat.search(category="Ski Boots", gender="Womens", min_condition="Good")["count"] >= 0


def test_read_only_catalog_cannot_be_written(cat):
    with pytest.raises(sqlite3.OperationalError):
        cat.con.execute("DELETE FROM listings")


def test_read_only_catalog_must_already_exist(tmp_path):
    with pytest.raises(FileNotFoundError, match="ski_catalog.build"):
        Catalog(tmp_path / "missing.db", read_only=True)


def test_count(cat):
    c = cat.count()
    assert c == {"listings": 30, "in_stock": 28}


def test_search_results_carry_the_original_link_and_date(cat):
    r = cat.search(query="Bent")["results"][0]
    assert r["original_url"].startswith("https://") and r["posted"]


def test_real_catalog_holds_only_real_listings(tmp_path):
    n = build_real(tmp_path / "real.db")
    c = Catalog(tmp_path / "real.db", read_only=True)
    sources = {r[0] for r in c.con.execute("SELECT DISTINCT source FROM listings")}
    assert n == c.count()["listings"] and n >= 27
    assert "synthetic" not in sources and sources >= {"evo.com"}
    assert len(REAL_LISTING_FILES()) >= 2


def test_shipped_listing_faq_does_not_promise_local_pickup():
    rec = enrich({"id": "T", "text": "Salomon QST 100 Skis - Used | 148 cm | Standard", "price_usd": 200,
                  "location": "evo.com (ships)", "status": "available", "source": "evo.com",
                  "original_url": "https://www.evo.com/x"})
    how = next(f["a"] for f in rec["faqs"] if f["q"] == "How do I get it?")
    assert "pickup" not in how.lower() and "evo.com" in how and "https://www.evo.com/x" in how
