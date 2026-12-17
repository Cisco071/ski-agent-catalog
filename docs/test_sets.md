# Frozen test sets

A test set is frozen before any extraction rule is changed, and scored exactly once with the rules frozen (CLAUDE.md rule 1). The hashes below prove the files were not edited after freezing: check with `shasum -a 256 <file>`.

## SidelineSwap (Phase 1 unseen test set)

| File | Frozen | SHA-256 |
|---|---|---|
| `data/real_listings_sidelineswap.json` (13 listings, S001–S013) | 2026-12-16, before any Phase 1 code change | `839859b5f3d632e1ef5abc515bc5a401c3e28450a95d03aefc75988c3c968670` |
| `data/real_gold_sidelineswap.json` | *pending: hand labels not yet written* | |

**Condition mapping (decided 2026-12-16, before any labels were written).** SidelineSwap sellers choose only *New* (never used) or *Used* ([SidelineSwap help](https://help.sidelineswap.com/hc/en-us/articles/360010361259-What-is-the-Definition-of-a-New-Item)). Mapping to the catalog scale:

- New -> `new`
- Used -> `null` (no grade), unless the listing's own wording gives one (for example "like new" -> `like new`, "beat up" -> `fair`), in which case that wording is labelled.

"Used" alone says nothing about wear, so it is not guessed as `good`.

Status: not yet scored.
