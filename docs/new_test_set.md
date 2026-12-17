# Collecting the REI Re/Supply test set

This set is the only unseen test of the Phase 1 fixes (CLAUDE.md rule 1). The evo.com set became development data as soon as bugs were fixed against it. Collect and label this set **before** the extraction code changes. Do not show it to Claude Code until the rules are frozen and it is scored once.

## What to collect

- **10–15 listings** from REI's used gear pages for snow sports (REI Re/Supply / "REI Used"), copied **by hand** from the public pages. No scripts and no scraping (CLAUDE.md rule 3).
- Aim for a mix that looks like real buyer demand: skis, ski boots, bindings, a snowboard, snowboard boots or bindings, a helmet, and outerwear if you see some. Take items as they come. Do not pick ones you think the rules will get right or wrong.
- Store **product facts only**: name, size, condition grade, price, link, date collected. No seller names, emails, phone numbers or addresses.

## File 1: `data/real_listings_rei.json`

This is a JSON list in the same shape as `data/real_listings_evo.json`, plus a `source` field:

```json
[
  {"id": "R001",
   "text": "<product name as shown> | <size as shown> | <condition grade as shown>",
   "price_usd": 0.00,
   "location": "rei.com (ships)",
   "posted": "2026-12-17",
   "status": "available",
   "original_url": "https://www.rei.com/used/p/...",
   "source": "rei.com"}
]
```

- `id`: R001, R002, … in order.
- `text`: copy the product name, size and condition exactly as the page shows them, joined with ` | `. Do not fix typos or add words (no "skis" if the page doesn't say it). If the page shows no size or no condition, leave that part out.
- `price_usd`: the used price shown, as a number.
- `posted`: the date you collected it (YYYY-MM-DD).
- `status`: `"available"`.

## File 2: `data/real_gold_rei.json`

This is a JSON object keyed by id, in the same shape as `data/real_gold_evo.json`. Write what is **actually true** of the item from the listing, not what you expect the parser to output.

```json
{
  "_note": "Real listings copied by hand from REI's public used snow gear pages on <date> (name, size, condition, price, link only). Labelled by hand. REI condition grades mapped to the catalog scale as follows, using REI's own published condition definitions: <REI grade> -> <catalog grade>, ...",
  "R001": {"brand": "Salomon", "category": "skis", "length_cm": 170, "boot_size_mondo": null,
           "waist_mm": 98, "condition": "good", "gender": "unisex"}
}
```

Labelling rules, the same ones used for the evo set:

| Field | Rule |
|---|---|
| `brand` | Canonical spelling without accents: `Volkl` (not Völkl), `Arc'teryx`, `CAPiTA`, `Lib Tech`. `null` if not stated. |
| `category` | One of: `skis`, `ski boots`, `bindings`, `snowboards`, `snowboard boots`, `snowboard bindings`, `helmets`, `goggles`, `poles`, `outerwear`. Skis sold with bindings count as `skis`. |
| `length_cm` | Skis, snowboards and poles only, as a number (`170`, not `"170cm"`). Otherwise `null`. |
| `boot_size_mondo` | Ski boots only, the mondo size (`26.5`). `null` for snowboard boots in US sizes. |
| `waist_mm` | Skis only, and only if stated or if the model number is the waist (Salomon QST 98 → 98). Otherwise `null`. A binding's brake width is **not** a waist: `null`. |
| `condition` | One of `new`, `like new`, `excellent`, `good`, `fair`, `worn`. Map REI's grade using **REI's own published definition** of that grade, and write the full mapping in `_note` before anything is scored. `null` if the listing gives no condition. |
| `gender` | `womens`, `mens` or `kids` only where the listing says so (including a "W" suffix on the model name); otherwise `unisex`. |

## When you're done

1. Save both files in `data/`.
2. Tell Claude Code they are in place. It will run `evals/check_test_set.py rei`, which reports only ids and field names with problems, never the listing text or values. It then records each file's SHA-256 in `docs/test_sets.md` and commits the two files on their own as the frozen test set.
3. If the checker reports a problem, fix it yourself. Claude Code will not open the files.
