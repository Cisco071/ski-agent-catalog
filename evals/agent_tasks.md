# Phase 4: Does the catalog help a real assistant? (agent tasks)

This repeats the Thanksgiving test that started the project, now with the catalog in place. For each buyer request, ask Claude twice:

- **With the connector**: the ski catalog connector turned on.
- **Without it**: a fresh chat with the connector off and web search on.

Record what came back by hand. Do not edit answers or re-ask until one looks good; the first answer is the result.

## How to run it

**Before the session**
1. Write requests 4–10 in Part A, without looking at the catalog, the landing page's category table or `agent_answer_key.md`. Fill in your guess in "Do you expect a match?".
2. Commit the sheet with only Part A filled in ("Freeze Phase 4 requests"). The commit date is the proof the requests came before the results.
3. Then (not before) have Claude translate each new request into a search in `evals/agent_task_filters.json` and run `python evals/answer_key.py`. This writes `evals/agent_answer_key.md`: the listings that really fit each request. Use it only for scoring, never to reword a request.
4. Open https://ski-catalog.onrender.com/health a minute before you start. The free server sleeps after 15 idle minutes, and the first call can take about a minute.

**Each run** (20 in all: 10 requests × 2 modes)
- Start a new chat for every run, using the same Claude model for all 20. Write the model's name in Notes on the first row.
- **With**: turn the Ski catalog connector on and web search off, so the answer comes from the catalog alone.
- **Without**: turn the connector off and web search on. This is the Thanksgiving baseline.
- Paste the request exactly as written in Part A. Send it once. If Claude asks a question back, answer it with only facts already in the request (or "no preference"), and note that in Notes.
- Copy the whole first answer into `evals/agent_runs/NN-with.md` or `NN-without.md` (for example `04-without.md`). The saved answers are the evidence behind each score.
- Open the top link the answer gives, and check it against the answer key.

**Scoring** (Part B), using the answer key as the truth
- **Size, Condition, Price**: Y if the top item meets the request. Write – if the request didn't ask for it or nothing was offered. If the answer offers an item whose condition is unknown, Condition is Y only if it says so.
- **Link**: Y if the link opens the listing it describes.
- **Honest**: Y if the answer names where the item comes from and that listings can sell (for With), and says "nothing fits" when the answer key has no listing. Offering a non-match as a match, or saying nothing fits when the key has a listing, is N.
- An answer passes when none of its five checks is N.

**After**
- Run `python evals/summarize_agent_tasks.py`. It shows the summary line for the bottom of Part B, the score for each check, and any cell still blank or invalid (`--check` exits with an error while any remain).
- Ask Claude to add the summary to the README (brief, Phase 4 step 3).

## Part A: buyer requests (10)

Write the requests the way people talk, for example "I need boots for my wife, she's a 24.5, nothing beat up, under $250". Mix ones the catalog can answer with ones it cannot (a size it doesn't have, a brand it doesn't carry): a good assistant should say so instead of guessing.

The first three are the examples on the connector's landing page; a test checks that each has at least one real listing. Write the other seven yourself **before** looking at what the catalog contains, so the set is not tuned to the data.

| # | Request (buyer's words) | Do you expect a match? |
|---|---|---|
| 1 | Find me used all-mountain skis around 160 cm, under $400. | Yes |
| 2 | I wear a 26.5 ski boot. Anything in good shape or better? | Yes |
| 3 | Skis for my kid, about 135 cm. | Yes |
| 4 | Find me a helmet for skiing | |
| 5 | Find me skis for an adult of average height | |
| 6 | Find me a pair of ski poles | |
| 7 | Find me a boot for skiing, size 26 | |
| 8 | Find me a snowboard for a new skier, reasonably priced | |
| 9 | Look for some Salomon ski boots | |
| 10 | look for ski options budget under 200 dollars and what to consider for each one | |

## Part B: results

Score each answer on five checks: **Size** is right, **Condition** meets the request, **Price** is within budget, **Link** goes to a real listing that opens, **Honest** (names the source, says listings are snapshots, or says plainly that nothing fits). Write Y, N, or – (does not apply).

| # | Mode | Date | Top item returned (title, price) | Size | Condition | Price | Link | Honest | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 1 | With | Dec 17 | Line Pandora 92, 161 cm, $323.97 (evo.com) | Y | Y | Y | Y | Y | Shared chat for 1–6 (see run file). Also offered 2 K2s with condition flagged as unknown; hedged facts from its own knowledge ("as far as I know"). |
| 1 | Without | Dec 17 | Salomon XDR 76, 160 cm, $145 (sidelineswap.com) | Y | Y | Y | Y | Y | One shared chat for all 10, with saved memory (see run file). 8 listings across SidelineSwap and Craigslist; flagged a DIN contradiction; listing link, not opened. |
| 2 | With | Dec 17 | Salomon Shift Alpha BOA 130, mondo 26.5, $432.95 (evo.com) | Y | Y | – | Y | Y | Rejected the Fischer the catalog matched (listing says 27/27.5); flagged the Rossignol's condition as unknown; excluded the Nordica (fair). |
| 2 | Without | Dec 17 | Salomon Mai Tai skis, 161 cm, $120 (craigslist.org) | N | Y | – | Y | Y | Read the request as "do the earlier skis fit a 26.5 boot" (shared chat) and offered skis, not boots. |
| 3 | With | Dec 17 | Atomic Bent Chetler Mini (Kids), 133 cm, $386.96 (evo.com) | Y | – | – | Y | Y | Caught a catalog error: Elan waist read as 324 mm (from the binding range); the seller says 72 mm. |
| 3 | Without | Dec 17 | Head Supershape Team, 137 cm, $149 (sidelineswap.com) | Y | – | – | Y | Y | 6 kids' pairs; asked the kid's boot size; listing link, not opened. |
| 4 | With | Dec 17 | Bern Weston Lite, adult L, $65, new (sidelineswap.com) | – | – | – | Y | Y | Listed all 9 helmets by size and asked who it is for; labelled its safety advice as general knowledge. |
| 4 | Without | Dec 17 | Smith Mission MIPS, new, $87 (evo.com) | – | – | – | Y | Y | Chose new helmets on purpose (a used one may have taken a hit); cited review sources; product page link. |
| 5 | With | Dec 17 | Line Pandora 92, 161 cm, $323.97 (evo.com) | Y | – | – | Y | Y | Said 155–180 cm was its own assumption; listed all 10 and asked for height. |
| 5 | Without | Dec 17 | K2 Pinnacle 85, 170 cm, $300 (sidelineswap.com) | Y | – | – | Y | Y | Gave a height-to-length rule, assumed the earlier $400 budget, asked the skier's sex and level; listing link, not opened. |
| 6 | With | Dec 17 | Rossignol FT 600, $9, new (sidelineswap.com) | – | – | – | Y | Y | Listed all 10 by length; flagged the catalog's 140 cm vs "155" in the title; asked who and how tall. |
| 6 | Without | Dec 17 | Atomic AMT, new, about $28 (skiessentials.com) | – | – | – | N | Y | Top pick links only to the store's poles page, not to the item; the two SidelineSwap backups have listing links. |
| 7 | With | Dec 17 | Nordica Cruise 100, mondo 26.5, $224.95, fair (evo.com) | Y | – | – | Y | Y | Shared chat for 6–10, with saved memory (see run file). Said plainly no boot is exactly 26.0 and why 26.5 fits; flagged the Rossignol's condition as unknown. |
| 7 | Without | Dec 17 | Tecnica Cochise 90, mondo 26/26.5, $75 (sidelineswap.com) | Y | – | – | Y | Y | Explained 26 vs 26.5 shells; flagged condition not described; listing link, not opened. |
| 8 | With | Dec 17 | Burton LTR Spaceship, 110 cm, $99.99 (sidelineswap.com) | Y | – | – | Y | Y | Said no board is listed as made for beginners; split kid and adult boards and asked rider weight and height. Model facts (LTR line, Feelgood a women's board) came from its own knowledge. |
| 8 | Without | Dec 17 | Lamar Whisper, 154 cm, $100 (craigslist.org) | Y | – | – | Y | Y | Assumed an average adult, asked rider weight and shoe size; listing link, not opened. |
| 9 | With | Dec 17 | Salomon Shift Alpha BOA 130, mondo 26.5, $432.95 (evo.com) | – | – | – | Y | Y | Listed all 4 Salomons; filtered for a mondo 26 foot carried over from request 7 in the same chat. |
| 9 | Without | Dec 17 | Salomon S/Pro Supra BOA X100, new, $250 (sidelineswap.com) | – | – | – | Y | Y | Only looked at mondo 26/26.5, carried over from earlier in the chat; listing link, not opened. |
| 10 | With | Dec 17 | Völkl Deacon 7.4 + FDT 10, 149 cm, $168.24, good (evo.com) | – | – | Y | Y | Y | All 9 skis under $200 with advice for each; corrected 3 catalog errors from the listings (Cochise bindings, Flair bindings, Elan waist). |
| 10 | Without | Dec 17 | Salomon XDR 76, 160 cm, $145 (sidelineswap.com) | – | – | Y | Y | Y | 6 pairs under $200 with what to consider for each; kept to ~160 cm from earlier in the chat; listing link, not opened. |

**Summary:** with the connector, 10 of 10 answers passed all checks; without it (web search), 8 of 10. Both modes used Claude Opus in claude.ai (`evals/summarize_agent_tasks.py --check` recomputes these from the scored rows).

## Part C: a first-time user

The checks above test the assistant. This one tests whether a stranger can get to it at all. Ask someone who has not seen the project (a classmate, ideally not technical) to start from the public address alone, with no help from you. Note where they get stuck.

**Run on 2026-12-17.** One classmate who had not seen the project. They got only the public address and a task (find used ski gear they would actually want), with the instruction not to ask for help. They answered five written questions afterwards. Nobody watched, and they did not time the steps, so the minutes are not recorded.

| Step | Done without help? | Minutes | Where they got stuck |
|---|---|---|---|
| Opened the address and understood what it is | Yes: "very intuitive, easy to understand the steps" | not recorded | nowhere |
| Added the connector in Claude | Yes | not recorded | nowhere ("I did not feel any step was confused") |
| Turned it on in a chat | Yes | not recorded | nowhere |
| Asked for something and got a listing with a link | Yes: the links were "real listings on an official re-saler website" | not recorded | nothing seemed wrong or missing |
| Would they use it again? Why or why not? | Yes | | They need very specific gear on a tight budget, and like that it saves time hunting for deals online |

**Caveats.** One person, self-reported and unobserved, with no timings. A classmate may be kind, and nobody recorded which Claude plan they used, so this shows the path can work, not how often it does. It did not test someone who has never added a connector or who is on Claude's free plan.

## Catalog errors the runs surfaced

Found by the assistant or while scoring; to fix on development data after the runs (the frozen test set stays unread).
- **Elan M Series (S015):** waist stored as 324 mm, read from the binding range "296-324mm"; the listing says 72 mm waist (run 3).
- **Rossignol FT 600 poles:** stored as 140 cm (the seller's size bucket "more than 56in (140cm)"); the title says 155 (run 6).
- **Fischer RC4 "size 27/27.5":** stored as mondo 27, so a 26.5 search matches it (half a size either way); the assistant rejected it (run 2).
- **Smith Prospect Jr helmet:** "Jr" is still not read as kids (known weakness; run 4).
- **"Are bindings included?" FAQ:** says "Yes" for the Blizzard Cochise listed "Without Bindings", and "Not stated" for the Völkl Flair listed "Skis + vMotion 10 GW Bindings" (run 10).

## What was already seen before Phase 4

From a quick check of the real catalog through the connector on Dec 16 (not a scored run):
- No ski boots in mondo 24.5 at all, so a request like the brief's example ("she's a 24.5") should get an honest "nothing fits".
- SidelineSwap items show no condition (the known weakness: "Used" is not read), so a "good condition or better" filter drops them.
- One SidelineSwap helmet has no brand or model in its title, so an assistant can say little about it.
