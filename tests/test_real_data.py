"""Every real listing file must load cleanly into the public catalog, and a frozen test set that
has not been scored yet must stay out of it (CLAUDE.md rules 1 and 3)."""
import json
import re
from pathlib import Path

import pytest

from ski_catalog import catalog as cat_mod
from ski_catalog.catalog import Catalog, build_real
from ski_catalog.enrich import enrich

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = {"id", "text", "price_usd", "location", "posted", "status", "original_url", "source"}
PERSONAL = {"seller", "seller_name", "name", "email", "phone", "address", "contact", "username"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _served_records():
    return [(f.name, r) for f in cat_mod.REAL_LISTING_FILES() for r in json.loads(f.read_text())]


@pytest.fixture(scope="module")
def real_catalog(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "catalog.db"
    build_real(db_path=db)
    return Catalog(db, read_only=True)


def test_unscored_test_sets_are_not_served():
    served = {f.name for f in cat_mod.REAL_LISTING_FILES()}
    for name in cat_mod.UNSCORED_TEST_SETS:
        assert f"real_listings_{name}.json" not in served


def test_unscored_test_set_ids_are_not_in_the_catalog(real_catalog):
    for name in cat_mod.UNSCORED_TEST_SETS:
        path = ROOT / "data" / f"real_listings_{name}.json"
        if not path.exists():
            continue
        # Only ids are read here, never listing text, so the set stays unseen.
        for lid in (r["id"] for r in json.loads(path.read_text())):
            assert "error" in real_catalog.get(lid), f"{lid} is served before it is scored"


def test_every_served_listing_has_product_facts_only():
    ids, urls = set(), set()
    for fname, r in _served_records():
        assert REQUIRED <= r.keys(), (fname, r.get("id"), REQUIRED - r.keys())
        assert not (PERSONAL & r.keys()), (fname, r["id"])
        assert r["id"] not in ids, f"duplicate id {r['id']} in {fname}"
        assert r["original_url"] not in urls, f"duplicate link for {r['id']}"
        ids.add(r["id"]); urls.add(r["original_url"])
        assert r["original_url"].startswith("https://"), r["id"]
        assert r["source"] in r["original_url"], r["id"]
        assert isinstance(r["price_usd"], (int, float)) and r["price_usd"] > 0, r["id"]
        assert DATE.match(r["posted"]) and DATE.match(r.get("collected", r["posted"])), r["id"]
        assert r.get("collected", r["posted"]) <= "2026-12-31"


def test_every_served_listing_enriches_into_a_usable_record():
    for fname, r in _served_records():
        e = enrich(r)
        assert e["title"] and e["price"] == r["price_usd"], r["id"]
        assert e["source"] == r["source"] and e["original_url"] == r["original_url"], r["id"]


def test_catalog_serves_every_listing(real_catalog):
    n = len(_served_records())
    assert real_catalog.count()["listings"] == n
    for _, r in _served_records():
        assert real_catalog.get(r["id"])["original_url"] == r["original_url"]


def test_collected_date_is_used_for_freshness(tmp_path):
    rec = {"id": "Z001", "text": "Salomon QST 98 skis | 171 cm | Used", "price_usd": 200.0,
           "location": "x (ships)", "posted": "2021-03-01", "collected": "2026-12-17",
           "status": "available", "original_url": "https://example.com/z", "source": "example.com"}
    cat_mod._build_records([enrich(rec)], tmp_path / "c.db")
    c = Catalog(tmp_path / "c.db", read_only=True)
    o = c.overview()
    assert o["collected_from"] == o["collected_to"] == "2026-12-17"
    hit = c.search(query="salomon")["results"][0]
    assert hit["collected"] == "2026-12-17" and hit["posted"] == "2021-03-01"


def test_listing_without_collected_date_falls_back_to_posted(tmp_path):
    rec = {"id": "Z002", "text": "K2 skis | 160 cm", "price_usd": 100.0, "location": "x", "posted": "2026-12-16",
           "status": "available", "original_url": "https://example.com/y", "source": "example.com"}
    cat_mod._build_records([enrich(rec)], tmp_path / "c.db")
    o = Catalog(tmp_path / "c.db", read_only=True).overview()
    assert o["collected_from"] == "2026-12-16"
