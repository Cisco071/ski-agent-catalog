# Frozen test sets

A test set is frozen before any extraction rule is changed, and scored exactly once with the rules frozen (CLAUDE.md rule 1). The hashes below prove the files were not edited after freezing: check with `shasum -a 256 <file>`.

## SidelineSwap (Phase 1 unseen test set)

| File | Frozen | SHA-256 |
|---|---|---|
| `data/real_listings_sidelineswap.json` (13 listings, S001–S013) | 2026-12-16, before any Phase 1 code change | `839859b5f3d632e1ef5abc515bc5a401c3e28450a95d03aefc75988c3c968670` |
| `data/real_gold_sidelineswap.json` | *pending: hand labels not yet written* | |

Status: not yet scored.
