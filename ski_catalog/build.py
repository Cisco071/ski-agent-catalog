"""python -m ski_catalog.build  ->  rebuilds catalog.db from data/raw_listings.json"""
from .catalog import build

if __name__ == "__main__":
    print(f"Built catalog.db with {build()} listings")
