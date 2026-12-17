"""Check a hand-collected real-listing test set without revealing its contents.

    python evals/check_test_set.py sidelineswap   # checks data/real_listings_sidelineswap.json + data/real_gold_sidelineswap.json

Problems are reported by listing id and field name only, never with listing text or
values, so the set can be validated while it is frozen (CLAUDE.md rule 1). When there
are no problems it prints the SHA-256 of both files, for recording in docs/test_sets.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LISTING_KEYS = {"id", "text", "price_usd", "location", "posted", "status", "original_url", "source"}
GOLD_KEYS = {"brand", "category", "length_cm", "boot_size_mondo", "waist_mm", "condition", "gender"}
CATEGORIES = {"skis", "ski boots", "bindings", "snowboards", "snowboard boots", "snowboard bindings",
              "helmets", "goggles", "poles", "outerwear"}
CONDITIONS = {"new", "like new", "excellent", "good", "fair", "worn", None}
GENDERS = {"womens", "mens", "kids", "unisex"}
STATUSES = {"available", "sold"}
# Keys that would hold personal data about a seller (CLAUDE.md rule 3).
PERSONAL_KEYS = {"seller", "seller_name", "name", "email", "phone", "address", "contact", "username"}


def _is_num_or_null(v) -> bool:
    return v is None or (isinstance(v, (int, float)) and not isinstance(v, bool))


def check(listings, gold) -> list[str]:
    """Return problems as 'ID: field: what is wrong' strings, without any values."""
    problems: list[str] = []
    if not isinstance(listings, list):
        return ["listings file: must be a JSON list"]
    if not isinstance(gold, dict):
        return ["gold file: must be a JSON object keyed by listing id"]

    ids = []
    for i, r in enumerate(listings):
        rid = r.get("id") if isinstance(r, dict) else None
        where = rid if isinstance(rid, str) and rid else f"listing #{i + 1}"
        if not isinstance(r, dict):
            problems.append(f"{where}: not a JSON object"); continue
        ids.append(rid)
        for k in sorted(LISTING_KEYS - r.keys()):
            problems.append(f"{where}: {k}: missing")
        for k in sorted(r.keys() & PERSONAL_KEYS):
            problems.append(f"{where}: {k}: personal data is not allowed")
        if "text" in r and not (isinstance(r["text"], str) and r["text"].strip()):
            problems.append(f"{where}: text: must be a non-empty string")
        if "price_usd" in r and not (isinstance(r["price_usd"], (int, float)) and r["price_usd"] > 0):
            problems.append(f"{where}: price_usd: must be a positive number")
        if "status" in r and r["status"] not in STATUSES:
            problems.append(f"{where}: status: must be available or sold")
        if "original_url" in r and not str(r["original_url"]).startswith("https://"):
            problems.append(f"{where}: original_url: must be an https link")
        if "source" in r and not (isinstance(r["source"], str) and r["source"]):
            problems.append(f"{where}: source: must be a non-empty string")

    dupes = sorted({x for x in ids if ids.count(x) > 1})
    for d in dupes:
        problems.append(f"{d}: id: used more than once")

    gold_ids = {k for k in gold if not k.startswith("_")}
    for rid in sorted(set(ids) - gold_ids):
        problems.append(f"{rid}: gold label missing")
    for gid in sorted(gold_ids - set(ids)):
        problems.append(f"{gid}: gold label has no matching listing")
    if "_note" not in gold:
        problems.append("gold file: _note: missing (record the condition-grade mapping there)")

    for gid in sorted(gold_ids):
        g = gold[gid]
        if not isinstance(g, dict):
            problems.append(f"{gid}: gold label is not a JSON object"); continue
        for k in sorted(GOLD_KEYS - g.keys()):
            problems.append(f"{gid}: {k}: missing in gold")
        for k in sorted(g.keys() - GOLD_KEYS):
            problems.append(f"{gid}: {k}: unexpected gold field")
        if "category" in g and g["category"] not in CATEGORIES:
            problems.append(f"{gid}: category: not an allowed category")
        if "condition" in g and g["condition"] not in CONDITIONS:
            problems.append(f"{gid}: condition: not on the catalog scale")
        if "gender" in g and g["gender"] not in GENDERS:
            problems.append(f"{gid}: gender: must be womens, mens, kids or unisex")
        if "brand" in g and not (g["brand"] is None or isinstance(g["brand"], str)):
            problems.append(f"{gid}: brand: must be text or null")
        for k in ("length_cm", "boot_size_mondo", "waist_mm"):
            if k in g and not _is_num_or_null(g[k]):
                problems.append(f"{gid}: {k}: must be a number or null")
    return problems


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2].strip())
        return 2
    name = argv[1]
    lpath, gpath = ROOT / "data" / f"real_listings_{name}.json", ROOT / "data" / f"real_gold_{name}.json"
    missing = [p.name for p in (lpath, gpath) if not p.exists()]
    if missing:
        print("Not found: " + ", ".join(missing))
        return 1
    try:
        listings, gold = json.loads(lpath.read_text()), json.loads(gpath.read_text())
    except json.JSONDecodeError as e:
        print(f"Invalid JSON at line {e.lineno}, column {e.colno} (fix the file and run again)")
        return 1
    problems = check(listings, gold)
    if problems:
        print(f"{len(problems)} problem(s):")
        print("\n".join("  " + p for p in problems))
        return 1
    print(f"OK: {len(listings)} listings, all labelled.")
    print(f"sha256  {sha256(lpath)}  data/{lpath.name}")
    print(f"sha256  {sha256(gpath)}  data/{gpath.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
