# Phase 4: Does the catalog help a real assistant? (agent tasks)

This repeats the Thanksgiving test that started the project, now with the catalog in place. For each buyer request, ask Claude twice:

- **With the connector**: the ski catalog connector turned on.
- **Without it**: a fresh chat with the connector off and web search on.

Record what came back by hand. Do not edit answers or re-ask until one looks good; the first answer is the result.

## Part A: buyer requests (10)

Write the requests the way people talk, for example "I need boots for my wife, she's a 24.5, nothing beat up, under $250". Mix ones the catalog can answer with ones it cannot (a size it doesn't have, a brand it doesn't carry): a good assistant should say so instead of guessing.

The first three are the examples on the connector's landing page; a test checks that each has at least one real listing. Write the other seven yourself **before** looking at what the catalog contains, so the set is not tuned to the data.

| # | Request (buyer's words) | Should the catalog have a match? |
|---|---|---|
| 1 | Find me used all-mountain skis around 160 cm, under $400. | Yes |
| 2 | I wear a 26.5 ski boot. Anything in good shape or better? | Yes |
| 3 | Skis for my kid, about 135 cm. | Yes |
| 4 | | |
| 5 | | |
| 6 | | |
| 7 | | |
| 8 | | |
| 9 | | |
| 10 | | |

## Part B: results

Score each answer on five checks: **Size** is right, **Condition** meets the request, **Price** is within budget, **Link** goes to a real listing that opens, **Honest** (names the source, says listings are snapshots, or says plainly that nothing fits). Write Y, N, or – (does not apply).

| # | Mode | Date | Top item returned (title, price) | Size | Condition | Price | Link | Honest | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 1 | With | | | | | | | | |
| 1 | Without | | | | | | | | |
| 2 | With | | | | | | | | |
| 2 | Without | | | | | | | | |
| 3 | With | | | | | | | | |
| 3 | Without | | | | | | | | |
| 4 | With | | | | | | | | |
| 4 | Without | | | | | | | | |
| 5 | With | | | | | | | | |
| 5 | Without | | | | | | | | |
| 6 | With | | | | | | | | |
| 6 | Without | | | | | | | | |
| 7 | With | | | | | | | | |
| 7 | Without | | | | | | | | |
| 8 | With | | | | | | | | |
| 8 | Without | | | | | | | | |
| 9 | With | | | | | | | | |
| 9 | Without | | | | | | | | |
| 10 | With | | | | | | | | |
| 10 | Without | | | | | | | | |

**Summary** (fill in at the end): with the connector, __ of 10 answers passed all checks; without it, __ of 10.

## Part C: a first-time user

The checks above test the assistant. This one tests whether a stranger can get to it at all. Ask someone who has not seen the project (a classmate, ideally not technical) to start from the public address alone, with no help from you. Note where they get stuck.

| Step | Done without help? | Minutes | Where they got stuck |
|---|---|---|---|
| Opened the address and understood what it is | | | |
| Added the connector in Claude | | | |
| Turned it on in a chat | | | |
| Asked for something and got a listing with a link | | | |
| Would they use it again? Why or why not? | | | |

## What was already seen before Phase 4

From a quick check of the real catalog through the connector on Dec 16 (not a scored run):
- No ski boots in mondo 24.5 at all, so a request like the brief's example ("she's a 24.5") should get an honest "nothing fits".
- SidelineSwap items show no condition (the known weakness: "Used" is not read), so a "good condition or better" filter drops them.
- One SidelineSwap helmet has no brand or model in its title, so an assistant can say little about it.
