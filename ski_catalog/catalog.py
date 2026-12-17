"""Build and query the agent catalog (SQLite with full-text search).

Design choices from the interviews:
- Agents trust stable pages; secondhand items sell within days. So every listing maps
  to a stable category page, and a sold listing answers with that page and live
  alternatives instead of a dead link.
- Agents should query a registered catalog before scraping the web. So search takes the
  structured filters a buyer agent would extract from a request (size, budget, condition).
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .enrich import CONDITION_ORDER, enrich

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "catalog.db"
DEFAULT_LISTINGS = ROOT / "data" / "raw_listings.json"

COLUMNS = ["id", "title", "brand", "model", "category", "condition", "gender", "age_group", "year",
           "length_cm", "waist_mm", "boot_size_mondo", "brake_width_mm", "style", "price", "currency", "availability",
           "target_country", "location", "posted", "original_url", "description", "url",
           "category_page", "completeness", "source", "source_condition"]
JSON_COLUMNS = ["missing_fields", "seller_prompts", "faqs"]


def build(listings_path: Path = DEFAULT_LISTINGS, db_path: Path = DEFAULT_DB) -> int:
    raw = json.loads(Path(listings_path).read_text())
    records = [enrich(r) for r in raw]
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    cols = ", ".join(COLUMNS + JSON_COLUMNS)
    con.execute(f"CREATE TABLE listings ({cols})")
    con.execute("CREATE VIRTUAL TABLE listings_fts USING fts5(id UNINDEXED, title, brand, model, category, description)")
    for rec in records:
        row = [rec.get(c) for c in COLUMNS] + [json.dumps(rec.get(c)) for c in JSON_COLUMNS]
        con.execute(f"INSERT INTO listings VALUES ({', '.join('?' * len(row))})", row)
        con.execute("INSERT INTO listings_fts VALUES (?, ?, ?, ?, ?, ?)",
                    [rec["id"], rec["title"], rec["brand"] or "", rec["model"] or "",
                     rec["category"] or "", rec["description"]])
    con.commit()
    con.close()
    return len(records)


class Catalog:
    def __init__(self, db_path: Path = DEFAULT_DB):
        db_path = Path(db_path)
        if not db_path.exists():
            build(db_path=db_path)
        self.con = sqlite3.connect(db_path, check_same_thread=False)
        self.con.row_factory = sqlite3.Row

    def _row(self, row: sqlite3.Row, full: bool = False) -> dict[str, Any]:
        d = dict(row)
        for c in JSON_COLUMNS:
            d[c] = json.loads(d[c])
        if not full:
            d = {k: d[k] for k in ("id", "title", "price", "currency", "condition", "length_cm",
                                   "waist_mm", "boot_size_mondo", "brake_width_mm", "gender", "location", "availability",
                                   "url", "category_page", "source")}
        return {k: v for k, v in d.items() if v is not None}

    def search(self, query: str = "", category: str | None = None, brand: str | None = None,
               min_length_cm: float | None = None, max_length_cm: float | None = None,
               boot_size_mondo: float | None = None, min_waist_mm: float | None = None,
               max_waist_mm: float | None = None, max_price: float | None = None,
               min_condition: str | None = None, gender: str | None = None,
               include_sold: bool = False, limit: int = 10) -> dict[str, Any]:
        where, params = [], []
        if category:
            where.append("l.category = ?"); params.append(category.lower())
        if brand:
            where.append("lower(l.brand) = ?"); params.append(brand.lower())
        if min_length_cm is not None:
            where.append("l.length_cm >= ?"); params.append(min_length_cm)
        if max_length_cm is not None:
            where.append("l.length_cm <= ?"); params.append(max_length_cm)
        if boot_size_mondo is not None:
            # Half a size either way still fits most feet; agents can narrow further.
            where.append("l.boot_size_mondo BETWEEN ? AND ?"); params += [boot_size_mondo - 0.5, boot_size_mondo + 0.5]
        if min_waist_mm is not None:
            where.append("l.waist_mm >= ?"); params.append(min_waist_mm)
        if max_waist_mm is not None:
            where.append("l.waist_mm <= ?"); params.append(max_waist_mm)
        if max_price is not None:
            where.append("l.price <= ?"); params.append(max_price)
        if min_condition:
            ok = CONDITION_ORDER[: CONDITION_ORDER.index(min_condition.lower()) + 1]
            where.append(f"l.condition IN ({', '.join('?' * len(ok))})"); params += ok
        if gender:
            # Unisex gear fits anyone except where the buyer asked for kids' sizes.
            g = gender.lower()
            where.append("l.gender IN (?, 'unisex')" if g != "kids" else "l.gender = ?"); params.append(g)
        if not include_sold:
            where.append("l.availability = 'in_stock'")

        terms = [t for t in "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in query).split() if t]
        if terms:
            fts = " OR ".join(f'"{t}"' for t in terms)
            sql = ("SELECT l.*, bm25(listings_fts) AS score FROM listings_fts f JOIN listings l ON l.id = f.id "
                   "WHERE listings_fts MATCH ?" + (" AND " + " AND ".join(where) if where else "") +
                   " ORDER BY score LIMIT ?")
            rows = self.con.execute(sql, [fts] + params + [limit]).fetchall()
        else:
            sql = ("SELECT l.* FROM listings l" + (" WHERE " + " AND ".join(where) if where else "") +
                   " ORDER BY l.completeness DESC, l.price ASC LIMIT ?")
            rows = self.con.execute(sql, params + [limit]).fetchall()
        results = [self._row(r) for r in rows]
        return {"count": len(results), "results": results,
                "source": "Secondhand ski agent catalog (prices in USD, local pickup)"}

    def get(self, listing_id: str) -> dict[str, Any]:
        row = self.con.execute("SELECT * FROM listings WHERE id = ?", [listing_id.upper()]).fetchone()
        if not row:
            return {"error": f"No listing {listing_id}."}
        rec = self._row(row, full=True)
        if rec["availability"] != "in_stock":
            page = self.category_page(rec["category_page"])
            message = ("This item has sold. Here is its stable category page with items still available."
                       if page["items"] else
                       "This item has sold and nothing similar is available right now. Check the category page again later.")
            return {"id": rec["id"], "title": rec["title"], "availability": "out_of_stock",
                    "message": message, "redirect_to": rec["category_page"], "alternatives": page["items"]}
        return rec

    def category_page(self, slug: str) -> dict[str, Any]:
        slug = slug if slug.startswith("/c/") else "/c/" + slug.lstrip("/")
        rows = self.con.execute(
            "SELECT * FROM listings WHERE (category_page = ? OR category_page LIKE ?) AND availability = 'in_stock' "
            "ORDER BY price ASC", [slug, slug + "/%"]).fetchall()
        if not rows:
            # Fall back to the parent page so the agent never hits a dead end.
            parent = slug.rsplit("/", 1)[0]
            if parent and parent != "/c" and parent != slug:
                page = self.category_page(parent)
                page["note"] = f"Nothing live at {slug}; showing the parent page {parent}."
                return page
        return {"page": slug, "count": len(rows), "items": [self._row(r) for r in rows]}

    def categories(self) -> dict[str, Any]:
        rows = self.con.execute(
            "SELECT category_page, COUNT(*) AS n FROM listings WHERE availability = 'in_stock' "
            "GROUP BY category_page ORDER BY category_page").fetchall()
        return {"pages": [{"page": r["category_page"], "live_items": r["n"]} for r in rows]}
