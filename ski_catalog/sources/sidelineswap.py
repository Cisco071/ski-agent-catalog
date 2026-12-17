"""SidelineSwap ("title | size | New/Used", link https://sidelineswap.com/gear/<sport>/<category>/...).

Two of SidelineSwap's own fields are read:
- its category, from the listing link, so "Snowboard With Bindings" stays a snowboard and
  "Snowboard or ski Goggles" stays goggles;
- its New/Used field, the last part of the text. Sellers can only choose New (never used) or
  Used. New maps to `new`; Used carries no grade, so the free-text rules keep any grade the
  seller wrote ("EXCELLENT") and otherwise condition stays empty (docs/test_sets.md).
"""
from __future__ import annotations

from typing import Any

PATH_CATEGORIES = {
    "skiing/skis": "skis",
    "skiing/boots": "ski boots",
    "skiing/bindings": "bindings",
    "skiing/poles": "poles",
    "skiing/ski-helmets": "helmets",
    "skiing/goggles": "goggles",
    "skiing/ski-pants-bibs": "outerwear",
    "skiing/jackets-coats": "outerwear",
    "snowboarding/snowboards": "snowboards",
    "snowboarding/boots": "snowboard boots",
    "snowboarding/bindings": "snowboard bindings",
    "snowboarding/helmets": "helmets",
    "snowboarding/goggles": "goggles",
    "snowboarding/jackets-and-coats": "outerwear",
    "snowboarding/jackets-coats": "outerwear",
    "apparel/jackets-coats": "outerwear",
}


def category_from_url(url: str) -> str | None:
    if "/gear/" not in (url or ""):
        return None
    parts = url.split("/gear/", 1)[1].split("/")
    return PATH_CATEGORIES.get("/".join(parts[:2]))


def adapt(raw: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    category = category_from_url(raw.get("original_url", ""))
    if category:
        out["category"] = category
    field = raw["text"].rsplit("|", 1)[-1].strip() if "|" in raw["text"] else ""
    if field in ("New", "Used"):
        out["source_condition"] = field
        if field == "New":
            out["condition"] = "new"
    return out
