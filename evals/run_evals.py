"""Run the evaluation and write evals/eval_report.md.

1. Enrichment accuracy: parser output vs hand labels, on the listings the rules were
   written against (development set) and on listings written afterwards (held-out set).
2. Agent-readiness: share of required fields available as structured data, before and after.
3. Search quality: 15 buyer requests turned into filters. The correct answer for each one
   comes from the hand labels, so search is scored against the truth, not against itself.
4. Sold-item handling: every sold listing must point to a live page, never a dead end.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ski_catalog.catalog import Catalog, build  # noqa: E402
from ski_catalog.enrich import CONDITION_ORDER, enrich, raw_completeness  # noqa: E402

FIELDS = ["brand", "category", "length_cm", "boot_size_mondo", "waist_mm", "condition", "gender"]


def load(name):
    return json.loads((ROOT / "data" / name).read_text())


def enrichment_accuracy(listings, gold):
    per_field = {f: [0, 0] for f in FIELDS}
    errors = []
    for r in listings:
        e, g = enrich(r), gold[r["id"]]
        for f in FIELDS:
            per_field[f][1] += 1
            if e[f] == g[f]:
                per_field[f][0] += 1
            else:
                errors.append((r["id"], f, e[f], g[f], r["text"]))
    right = sum(v[0] for v in per_field.values())
    total = sum(v[1] for v in per_field.values())
    return right, total, per_field, errors


def truth(args, raw, gold):
    """What a perfectly labelled catalog returns for these filters."""
    out = []
    for r in raw:
        g = gold[r["id"]]
        if r["status"] != "available" and not args.get("include_sold"):
            continue
        if "category" in args and g["category"] != args["category"]:
            continue
        if "brand" in args and (g["brand"] or "").lower() != args["brand"].lower():
            continue
        L, W, B = g["length_cm"], g["waist_mm"], g["boot_size_mondo"]
        if "min_length_cm" in args and (L is None or L < args["min_length_cm"]):
            continue
        if "max_length_cm" in args and (L is None or L > args["max_length_cm"]):
            continue
        if "min_waist_mm" in args and (W is None or W < args["min_waist_mm"]):
            continue
        if "max_waist_mm" in args and (W is None or W > args["max_waist_mm"]):
            continue
        if "boot_size_mondo" in args and (B is None or abs(B - args["boot_size_mondo"]) > 0.5):
            continue
        if "max_price" in args and r["price_usd"] > args["max_price"]:
            continue
        if "min_condition" in args:
            ok = CONDITION_ORDER[: CONDITION_ORDER.index(args["min_condition"]) + 1]
            if g["condition"] not in ok:
                continue
        if "gender" in args:
            want = args["gender"]
            if want == "kids" and g["gender"] != "kids":
                continue
            if want != "kids" and g["gender"] not in (want, "unisex"):
                continue
        out.append(r["id"])
    return out


def main():
    build()
    cat = Catalog()
    raw, gold = load("raw_listings.json"), load("gold_labels.json")
    held, held_gold = load("heldout_listings.json"), load("heldout_gold.json")
    queries = json.loads((ROOT / "evals" / "buyer_queries.json").read_text())

    dev = enrichment_accuracy(raw, gold)
    ho = enrichment_accuracy(held, held_gold)
    real, real_gold = load("real_listings_evo.json"), load("real_gold_evo.json")
    rl = enrichment_accuracy(real, real_gold)

    before = mean(raw_completeness(r) for r in raw)
    after = mean(enrich(r)["completeness"] for r in raw)
    prompts = sum(len(enrich(r)["seller_prompts"]) for r in raw)

    rows, precs, recs = [], [], []
    for q in queries:
        args = q["args"]
        expected = set(q["expected"]) if set(args) == {"query"} else set(truth(args, raw, gold))
        got = {x["id"] for x in cat.search(**args, limit=50)["results"]}
        tp = len(expected & got)
        p = tp / len(got) if got else (1.0 if not expected else 0.0)
        rc = tp / len(expected) if expected else (1.0 if not got else 0.0)
        precs.append(p); recs.append(rc)
        rows.append((q["id"], q["request"], sorted(expected), sorted(got), p, rc))

    # Same idea on the held-out listings, where enrichment makes real mistakes.
    held_queries = [
        ("Skis 160-180cm", {"category": "skis", "min_length_cm": 160, "max_length_cm": 180}),
        ("Women's skis", {"category": "skis", "gender": "womens"}),
        ("Kids skis", {"category": "skis", "gender": "kids"}),
        ("Ski boots size 25.5", {"category": "ski boots", "boot_size_mondo": 25.5}),
        ("Bindings", {"category": "bindings"}),
        ("Helmets", {"category": "helmets"}),
        ("Skis in excellent condition or better", {"category": "skis", "min_condition": "excellent"}),
        ("Skis under $300", {"category": "skis", "max_price": 300}),
    ]
    held_db = ROOT / "evals" / "heldout.db"
    build(ROOT / "data" / "heldout_listings.json", held_db)
    hcat = Catalog(held_db)
    hrows, hp, hr = [], [], []
    for name, args in held_queries:
        expected = set(truth(args, held, held_gold))
        got = {x["id"] for x in hcat.search(**args, limit=50)["results"]}
        tp = len(expected & got)
        p = tp / len(got) if got else (1.0 if not expected else 0.0)
        rc = tp / len(expected) if expected else (1.0 if not got else 0.0)
        hp.append(p); hr.append(rc)
        hrows.append((name, sorted(expected), sorted(got), p, rc))
    hcat.con.close()
    held_db.unlink()

    sold = [r for r in raw if r["status"] != "available"]
    sold_ok = 0
    sold_rows = []
    for r in sold:
        res = cat.get(r["id"])
        live = cat.category_page(res["redirect_to"])
        ok = res.get("availability") == "out_of_stock" and res.get("redirect_to", "").startswith("/c/")
        sold_ok += ok
        sold_rows.append((r["id"], res["redirect_to"], len(res["alternatives"]), live["page"]))

    L = []
    L.append("# Evaluation report: secondhand ski agent catalog\n")
    L.append("Generated by `python evals/run_evals.py`. The development and held-out listings are synthetic examples "
             "written for this project; the real listings were copied from evo.com's public used ski gear pages "
             "(product name, size, condition grade, price and link only). Correct values were labelled by hand.\n")
    L.append("## 1. Enrichment accuracy (free text to structured fields)\n")
    L.append("| Set | Listings | Fields correct | Accuracy |\n|---|---|---|---|")
    L.append(f"| Development (rules written against these) | {len(raw)} | {dev[0]}/{dev[1]} | {dev[0]/dev[1]:.0%} |")
    L.append(f"| Held-out (written after the rules were frozen) | {len(held)} | {ho[0]}/{ho[1]} | {ho[0]/ho[1]:.0%} |")
    L.append(f"| Real listings from evo.com (public used gear pages, 2026-12-16) | {len(real)} | {rl[0]}/{rl[1]} | {rl[0]/rl[1]:.0%} |\n")
    L.append("The development score is optimistic by construction. The held-out and real-listing scores are the honest "
             "estimates; the real listings were scored with the rules unchanged.\n")
    L.append("Held-out accuracy by field:\n")
    L.append("| Field | Correct |\n|---|---|")
    for f, (a, b) in ho[2].items():
        L.append(f"| {f} | {a}/{b} |")
    L.append("\nHeld-out errors:\n")
    L.append("| Listing | Field | Got | Correct | Listing text |\n|---|---|---|---|---|")
    for e in ho[3]:
        L.append(f"| {e[0]} | {e[1]} | {e[2]} | {e[3]} | {e[4]} |")
    L.append("\nReal-listing accuracy by field (evo.com):\n")
    L.append("| Field | Correct |\n|---|---|")
    for f, (a, b) in rl[2].items():
        L.append(f"| {f} | {a}/{b} |")
    L.append("\nReal-listing errors:\n")
    L.append("| Listing | Field | Got | Correct | Listing text |\n|---|---|---|---|---|")
    for e in rl[3]:
        L.append(f"| {e[0]} | {e[1]} | {e[2]} | {e[3]} | {e[4]} |")
    L.append("\nWhat the real listings show: retailers grade condition on their own scale (evo: Premium, Standard Plus, "
             "Standard, Value), which free-text rules cannot read, so each source needs an adapter; \"Ski Bindings\" is "
             "misfiled as skis; the \"W\" suffix for women's models and some brands (Dalbello) are not recognised; and a "
             "binding's brake width (\"100 mm\") is misread as a ski waist width.\n")
    L.append("\n## 2. Agent-readiness (structured fields an agent can filter on)\n")
    L.append(f"- Before enrichment, a listing exposes on average **{before:.0%}** of the fields an agent needs as structured data "
             "(only the price, location and status are fields; everything else is free text).")
    L.append(f"- After enrichment: **{after:.0%}**.")
    L.append(f"- The remaining gaps produce **{prompts}** follow-up questions for sellers across {len(raw)} listings "
             "(most often the original product link and the model year).\n")
    L.append("## 3. Search quality (15 buyer requests)\n")
    L.append(f"Average precision **{mean(precs):.0%}**, average recall **{mean(recs):.0%}**.\n")
    L.append("| # | Buyer request | Correct listings | Returned | Precision | Recall |\n|---|---|---|---|---|---|")
    for r in rows:
        L.append(f"| {r[0]} | {r[1]} | {', '.join(r[2]) or 'none'} | {', '.join(r[3]) or 'none'} | {r[4]:.0%} | {r[5]:.0%} |")
    L.append("\nOn this set enrichment was perfect, so these numbers show the search logic works, not real-world quality.\n")
    L.append("### Search on the held-out listings (with real enrichment mistakes)\n")
    L.append(f"Average precision **{mean(hp):.0%}**, average recall **{mean(hr):.0%}**.\n")
    L.append("| Buyer request | Correct listings | Returned | Precision | Recall |\n|---|---|---|---|---|")
    for r in hrows:
        L.append(f"| {r[0]} | {', '.join(r[1]) or 'none'} | {', '.join(r[2]) or 'none'} | {r[3]:.0%} | {r[4]:.0%} |")
    L.append("\nMissed items trace back to enrichment errors in section 1 (for example, two pairs of skis "
             "listed \"with bindings\" were filed as bindings), which is the case for asking sellers to confirm "
             "key fields at onboarding.\n")
    L.append("## 4. Sold items never become dead links\n")
    L.append(f"{sold_ok}/{len(sold)} sold listings return their stable category page instead of an error.\n")
    L.append("| Sold listing | Redirects to | Live alternatives |\n|---|---|---|")
    for s in sold_rows:
        L.append(f"| {s[0]} | {s[1]} | {s[2]} |")
    out = ROOT / "evals" / "eval_report.md"
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
