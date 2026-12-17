"""Rebuild the catalog database.

    python -m ski_catalog.build                 # catalog.db from data/raw_listings.json (synthetic, for local use and evals)
    python -m ski_catalog.build --real          # catalog.db from data/real_listings_*.json (the public connector)
    python -m ski_catalog.build --real --out PATH
"""
import argparse
from pathlib import Path

from .catalog import DEFAULT_DB, build, build_real

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Rebuild the catalog database.")
    ap.add_argument("--real", action="store_true", help="real listings only (data/real_listings_*.json)")
    ap.add_argument("--out", type=Path, default=DEFAULT_DB, help="database path (default: catalog.db)")
    a = ap.parse_args()
    n = build_real(a.out) if a.real else build(db_path=a.out)
    print(f"Built {a.out} with {n} {'real' if a.real else 'synthetic'} listings")
