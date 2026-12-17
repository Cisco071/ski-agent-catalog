# Frozen test sets

A test set is frozen before any extraction rule is changed, and scored exactly once with the rules frozen (CLAUDE.md rule 1). The hashes below prove the files were not edited after freezing: check with `shasum -a 256 <file>`.

## SidelineSwap 3 (fresh test set, frozen 2026-12-17, not yet labelled or scored)

| File | Frozen | SHA-256 |
|---|---|---|
| `data/real_listings_sidelineswap3.json` (100 listings) | 2026-12-17, before any extraction change against the new listings | `3717fdd74a1994f71311926352689019b48007bf6106117475e07453d33befc3` |
| `data/real_gold_sidelineswap3.json` | not yet labelled | |

**Where it came from.** On 2026-12-17 Francisco collected 1,000 more SidelineSwap listings: he took screenshots of SidelineSwap's public listing pages and had an AI assistant transcribe them into rows (no automated crawling). Transcription errors are possible, and the labels should be checked against the listing link (`ski_listings_1000_2026-12-17.json`, SHA-256 `0256c77025e32b2f0f0372830706a0946e9ded159f7f0971a3d667b5c8f6e869`, kept out of git in `data/incoming/`). Each row gave the category, title, size, New/Used, price, link and posted date; no seller data. None duplicated a listing already in the catalog. They became S114–S1113. 100 were picked at random (`random.Random(20261218).sample` over the sorted ids) as this test set; the other 900 went into the catalog as `data/real_listings_sidelineswap_dec17b.json`.

**What the parser session has seen.** Before the split, a summary printed by mistake showed about 60 of the 1,000 titles (mostly skis) to the session that changes the parser. Which of them landed in the test set is not known. The one fix made afterwards (mondo size read before a US size, `tests/test_enrich_phase4_fixes.py`) came from development listings in `real_listings_sidelineswap_dec17b.json`, not from the test set.

**Rules until it is scored.** Same as set 2: kept out of the catalog (`UNSCORED_TEST_SETS`), labelled by a separate agent from the listing text only, checked only with `python evals/check_test_set.py sidelineswap3`, scored once with the rules frozen (switch `TEST_SET` and `SCORES` in `evals/run_evals.py` first), then released into the catalog.

## SidelineSwap 2 (fresh test set, frozen 2026-12-17, not yet scored)

| File | Frozen | SHA-256 |
|---|---|---|
| `data/real_listings_sidelineswap2.json` (25 listings) | 2026-12-17, before any extraction change against the new listings | `d5985728755ba2800afb6a09659ab7e99dac5e719fbce3ae147b5f80cf2591ba` |
| `data/real_gold_sidelineswap2.json` (25 labels) | 2026-12-17, before any fix made after Phase 4 | `bbb86d447d72bb218811e4ce518548d7074913fec30fac3646adfd73c72b7286` |

**Where it came from.** On 2026-12-17 Francisco collected 113 SidelineSwap listings by hand (`sidelineswap_listings.json`, SHA-256 `b7e1c99d8eb494a5b8970e08dfbcea3f2f7eb1d0dcf2e81e7470f751eddcc804`, kept out of git). 13 were the existing S001–S013, unchanged. Of the 100 new ones (S014–S113), 25 were picked at random (`random.Random(20261217).sample` over the sorted ids) as this test set; the other 75 went into the public catalog as `data/real_listings_sidelineswap_dec17.json`. The split was done by script and printed only ids, so the session that changes the parser has not read these 25 listings.

Test ids: S014 S018 S019 S020 S022 S024 S028 S036 S044 S046 S048 S050 S055 S056 S061 S062 S063 S064 S071 S077 S078 S082 S086 S098 S110.

**How the labels were made.** A separate Claude agent wrote them from the listing text and link only. It started with no conversation context, read only the listings, the labelling rules (`docs/new_test_set.md`), the earlier gold file's format and the checker; it did not read the parser code, run the parser, or open the listing pages. Its report back gave only ids and field names, so the session that fixes the parser has not seen the listings or labels. Checked by hand on 2026-12-17: Francisco reviewed all 38 SidelineSwap labels (the 13 from Phase 1 and the 25 from set 2) in a review sheet, alongside each listing's text and link, and approved them with no corrections. The labels and the scores computed from them stand unchanged; the frozen label files were not edited, so their hashes still match. Fields it flagged as uncertain: S036 boot_size_mondo, S036 gender, S055 brand, S098 brand, S061 brand, S028 brand, S110 gender.

**Scored once on 2026-12-17: 169/175 fields (97%), at commit `4d18c61`** (`evals/test_set_scores_sidelineswap2.json`). The rules were frozen first; the fixes before it were made only against development data. The 25 are now in the catalog and are development data. Earlier rules, kept for the record:  The listings are kept out of the public catalog (`UNSCORED_TEST_SETS` in `ski_catalog/catalog.py`; a test checks none is served). Labels are written by a separate agent from the listing text only, with the same condition mapping as below. Check the files only with `python evals/check_test_set.py sidelineswap2`. Score once, with the rules frozen, then remove the name from `UNSCORED_TEST_SETS` so the 25 join the catalog.

## SidelineSwap (Phase 1 unseen test set)

| File | Frozen | SHA-256 |
|---|---|---|
| `data/real_listings_sidelineswap.json` (13 listings, S001–S013) | 2026-12-16, before any Phase 1 code change | `839859b5f3d632e1ef5abc515bc5a401c3e28450a95d03aefc75988c3c968670` |
| `data/real_gold_sidelineswap.json` (13 labels) | 2026-12-16, before any Phase 1 code change | `2e668e82e509ec95efc21b1ba5ee16ed2d125ecb991474420ecb7b3d27e4f513` |

**Condition mapping (decided 2026-12-16, before any labels were written).** SidelineSwap sellers choose only *New* (never used) or *Used* ([SidelineSwap help](https://help.sidelineswap.com/hc/en-us/articles/360010361259-What-is-the-Definition-of-a-New-Item)). Mapping to the catalog scale:

- New -> `new`
- Used -> `null` (no grade), unless the listing's own wording gives one (for example "like new" -> `like new`, "beat up" -> `fair`), in which case that wording is labelled.

"Used" alone says nothing about wear, so it is not guessed as `good`.

**How the labels were made.** A separate Claude agent wrote them from the listing text only. It started with no conversation context, did not read the parser code, did not run the parser, and did not open the listing pages. Its report back gave only ids and field names, so the session that fixes the parser has not seen the listings or labels. Checked by hand on 2026-12-17: Francisco reviewed all 38 SidelineSwap labels (the 13 from Phase 1 and the 25 from set 2) in a review sheet, alongside each listing's text and link, and approved them with no corrections. The labels and the scores computed from them stand unchanged; the frozen label files were not edited, so their hashes still match. The labeller flagged 7 labels as uncertain: S004 gender, S005 gender, S006 category, S006 boot_size_mondo, S008 gender, S012 gender, S013 boot_size_mondo.

*On 2026-12-17 the git history was rewritten once, to remove classmates' names before the repository was made public. Only README.md and docs/hours_log.csv changed; every commit keeps its original date and order, and the frozen files and their SHA-256 hashes are untouched. Commit IDs cited here are the new ones (`eb8765a` became `d3d0ecc`).*

**Status: scored once on 2026-12-16 at commit `d3d0ecc`: 76/91 fields correct (84%).** The hashes were re-checked just before scoring and matched. The result is in `evals/test_set_scores.json`. From now on this set is development data.
