# Collecting the SidelineSwap test set

This set is the only unseen test of the Phase 1 fixes (CLAUDE.md rule 1). The evo.com set became development data as soon as bugs were fixed against it. Collect and label this set **before** the extraction code changes. Do not show it to Claude Code (no pasting into the chat) until the rules are frozen and it is scored once.

SidelineSwap (sidelineswap.com) is an online marketplace where people sell used sports gear. Its listings are written by individual sellers, which is the free-text kind of listing this catalog is built for. REI was considered first, but its used gear is sold in stores only.

## What to collect

- **10–15 listings** from SidelineSwap's ski and snowboard categories, copied **by hand** from the public listing pages. No scripts and no scraping (CLAUDE.md rule 3).
- Aim for a mix: skis, ski boots, bindings, a snowboard, snowboard boots or bindings, a helmet, and outerwear if you see some. Take items in the order they appear. Do not pick ones you think the rules will get right or wrong.
- Store **product facts only**: title, size, condition, price, link, date collected. **Never copy seller usernames, names, locations, or anything from the description that identifies a person.**

## File 1: `data/real_listings_sidelineswap.json`

This is a JSON list in the same shape as `data/real_listings_evo.json`, plus a `source` field:

```json
[
  {"id": "S001",
   "text": "<listing title as shown> | <size as shown> | <condition as shown>",
   "price_usd": 0.00,
   "location": "sidelineswap.com (ships)",
   "posted": "2026-12-17",
   "status": "available",
   "original_url": "https://sidelineswap.com/gear/...",
   "source": "sidelineswap.com"}
]
```

- `id`: S001, S002, … in order.
- `text`: copy the listing title, size and condition exactly as the page shows them, joined with ` | `. Do not fix typos or add words (no "skis" if the title doesn't say it). If the page shows no size or no condition, leave that part out. Do not copy the description.
- `price_usd`: the asking price shown, as a number.
- `posted`: the date you collected it (YYYY-MM-DD).
- `status`: `"available"`.

## File 2: `data/real_gold_sidelineswap.json`

This is a JSON object keyed by id, in the same shape as `data/real_gold_evo.json`. Write what is **actually true** of the item from the listing (title, size, condition, and the item details shown on the page), not what you expect the parser to output.

```json
{
  "_note": "Real listings copied by hand from SidelineSwap's public ski and snowboard listings on <date> (title, size, condition, price, link only; no seller data). Labelled by hand. SidelineSwap condition labels mapped to the catalog scale as follows, using SidelineSwap's own condition definitions: <SidelineSwap label> -> <catalog grade>, ...",
  "S001": {"brand": "Salomon", "category": "skis", "length_cm": 170, "boot_size_mondo": null,
           "waist_mm": 98, "condition": "good", "gender": "unisex"}
}
```

**Easiest way:** run `.venv/bin/python evals/label_test_set.py sidelineswap` in your own terminal. It asks for the condition mapping, then shows one listing at a time and asks for each field, offering only the allowed values. It saves after every listing, so you can stop with Ctrl-C and run it again to continue.

Write the condition mapping in `_note` **first**, from SidelineSwap's own definitions of its condition labels, before you label any item.

Labelling rules, the same ones used for the evo set:

| Field | Rule |
|---|---|
| `brand` | Canonical spelling without accents: `Volkl` (not Völkl), `Arc'teryx`, `CAPiTA`, `Lib Tech`. `null` if not stated. |
| `category` | One of: `skis`, `ski boots`, `bindings`, `snowboards`, `snowboard boots`, `snowboard bindings`, `helmets`, `goggles`, `poles`, `outerwear`. Skis sold with bindings count as `skis`. |
| `length_cm` | Skis, snowboards and poles only, as a number (`170`, not `"170cm"`). Otherwise `null`. |
| `boot_size_mondo` | Ski boots only, the mondo size (`26.5`). `null` for snowboard boots in US sizes. |
| `waist_mm` | Skis only, and only if stated or if the model number is the waist (Salomon QST 98 → 98). Otherwise `null`. A binding's brake width is **not** a waist: `null`. |
| `condition` | One of `new`, `like new`, `excellent`, `good`, `fair`, `worn`, using your mapping in `_note`. `null` if the listing gives no condition. |
| `gender` | `womens`, `mens` or `kids` only where the listing says so (including a "W" suffix on the model name); otherwise `unisex`. |

## When you're done

1. Save both files in `data/`.
2. Run the checker yourself and fix anything it reports:
   ```bash
   .venv/bin/python evals/check_test_set.py sidelineswap
   ```
   It reports only ids and field names, never listing text or values. When it prints `OK` and two hashes, you're done.
3. Tell Claude Code the files are in place. It runs the same checker, records each file's SHA-256 in `docs/test_sets.md`, and commits the two files on their own as the frozen test set, without opening them.
