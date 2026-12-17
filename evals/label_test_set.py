"""Hand-label a real-listing test set in the terminal, one listing at a time.

    python evals/label_test_set.py sidelineswap

Reads data/real_listings_<name>.json and writes data/real_gold_<name>.json in the format
evals/check_test_set.py expects. It saves after every listing, so you can stop (Ctrl-C)
and run it again to carry on where you left off.

Run it yourself: it shows the listings, and the test set must stay unseen by Claude
Code until it is scored (CLAUDE.md rule 1).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CATEGORIES = ["skis", "ski boots", "bindings", "snowboards", "snowboard boots", "snowboard bindings",
              "helmets", "goggles", "poles", "outerwear"]
CONDITIONS = ["new", "like new", "excellent", "good", "fair", "worn"]
GENDERS = ["unisex", "mens", "womens", "kids"]
HAS_LENGTH = {"skis", "snowboards", "poles"}


def _menu(options):
    return "  " + "   ".join(f"{i}) {o}" for i, o in enumerate(options, 1))


def ask_choice(ask, say, prompt, options, blank=None, blank_label=None):
    """Pick by number or by exact name. Blank returns `blank` when blank_label is given."""
    say(_menu(options))
    hint = f" [blank = {blank_label}]" if blank_label else ""
    while True:
        a = ask(f"{prompt}{hint}: ").strip().lower()
        if not a and blank_label:
            return blank
        if a.isdigit() and 1 <= int(a) <= len(options):
            return options[int(a) - 1]
        if a in options:
            return a
        say("  Not one of the options; type its number or name.")


def ask_number(ask, say, prompt):
    """A positive number, or blank for null."""
    while True:
        a = ask(f"{prompt} [blank = not stated]: ").strip().lower()
        for unit in ("cm", "mm"):
            a = a.removesuffix(unit).strip()
        if not a:
            return None
        try:
            v = float(a)
        except ValueError:
            say("  Type a number such as 170 or 26.5, or leave it blank.")
            continue
        if v <= 0:
            say("  It must be more than 0.")
            continue
        return int(v) if v == int(v) else v


def ask_mapping(ask, say, posted):
    say("\nFirst, the condition mapping. Use SidelineSwap's own definitions of its condition labels.")
    say("Enter each label exactly as SidelineSwap shows it, then the catalog grade it means.")
    pairs = []
    while True:
        label = ask("SidelineSwap condition label [blank = done]: ").strip()
        if not label:
            if pairs:
                break
            say("  Enter at least one label.")
            continue
        grade = ask_choice(ask, say, f"  '{label}' maps to", CONDITIONS)
        pairs.append(f"{label} -> {grade}")
    return (f"Real listings copied by hand from SidelineSwap's public ski and snowboard listings on {posted} "
            "(title, size, condition, price, link only; no seller data). Labelled by hand. "
            "SidelineSwap condition labels mapped to the catalog scale as follows, using SidelineSwap's own "
            "condition definitions: " + ", ".join(pairs) + ".")


def ask_listing(ask, say, r):
    say(f"\n{r['id']}  {r['text']}")
    say(f"      ${r['price_usd']}   {r['original_url']}")
    while True:
        brand = ask("Brand (canonical spelling, e.g. Volkl, CAPiTA) [blank = not stated]: ").strip() or None
        category = ask_choice(ask, say, "Category", CATEGORIES)
        length = ask_number(ask, say, "Length in cm") if category in HAS_LENGTH else None
        mondo = ask_number(ask, say, "Mondo size") if category == "ski boots" else None
        waist = ask_number(ask, say, "Waist width in mm (stated, or model number = waist)") if category == "skis" else None
        condition = ask_choice(ask, say, "Condition (catalog grade, via your mapping)", CONDITIONS,
                               blank=None, blank_label="no condition given")
        gender = ask_choice(ask, say, "Gender (only if stated, incl. a W suffix)", GENDERS,
                            blank="unisex", blank_label="unisex")
        g = {"brand": brand, "category": category, "length_cm": length, "boot_size_mondo": mondo,
             "waist_mm": waist, "condition": condition, "gender": gender}
        say("  " + ", ".join(f"{k}={v}" for k, v in g.items()))
        if ask("Save this label? [y/n]: ").strip().lower() in ("y", "yes"):
            return g
        say("  Starting this listing again.")


def _save(gold_path: Path, gold: dict) -> None:
    lines = [f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in gold.items()]
    gold_path.write_text("{\n" + ",\n".join(lines) + "\n}\n")


def label(listings_path: Path, gold_path: Path, ask=input, say=print) -> dict:
    listings = json.loads(Path(listings_path).read_text())
    gold_path = Path(gold_path)
    gold = json.loads(gold_path.read_text()) if gold_path.exists() else {}
    if "_note" not in gold:
        gold = {"_note": ask_mapping(ask, say, listings[0].get("posted", "")), **gold}
        _save(gold_path, gold)
    todo = [r for r in listings if r["id"] not in gold]
    say(f"\n{len(listings) - len(todo)} of {len(listings)} already labelled; {len(todo)} to go.")
    for n, r in enumerate(todo, 1):
        say(f"\n--- {n} of {len(todo)} ---")
        gold[r["id"]] = ask_listing(ask, say, r)
        _save(gold_path, gold)
    say(f"\nDone. Saved {gold_path}. Now run: .venv/bin/python evals/check_test_set.py "
        f"{gold_path.stem.removeprefix('real_gold_')}")
    return gold


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python evals/label_test_set.py sidelineswap")
        return 2
    name = argv[1]
    lp = ROOT / "data" / f"real_listings_{name}.json"
    if not lp.exists():
        print(f"Not found: data/{lp.name}")
        return 1
    try:
        label(lp, ROOT / "data" / f"real_gold_{name}.json")
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Labels so far are saved; run the same command to continue.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
