# How `search all` merges its sources: a gain for hits that hold every word

Measured 2026-12-03 for [cli-core #3672](https://github.com/WireCatLabs/cli-core/pull/3672). Synthetic stores only; no
real message or account. Same queries, stores and sandbox as [ranking-faults](../ranking-faults/README.md).

## Why we ran it

`search all` searches each source (messages, mail, notes and documents, …) on its own and then merges the lists
(`oneList`, `cli-core:src/services/search-all-rank.ts`). Today it puts each source's best hit first, then every other
hit by its meaning score (cosine). Part 3 of [ranking-faults](../ranking-faults/README.md) left two open problems:

1. **A short chat message that holds the answer ranked #12** (10x u01, «Федор Логинов осень 2024 съемка товаров
   студия»); Mem0 ranked it #1. The suspected cause was that short messages lose to long mails by meaning.
2. **An any-word retry fixed that message but lowered the key-at-#1 count.** The retry brings one-word hits, such
   as an «ок» reply, and the "each source's best hit first" rule lifts them above strong hits from other sources.

The question: is there a better merge, with or without the retry, that raises the totals at both store sizes and
loses no question? The rule: a variant that lowers a total, or loses a question big (gate below), does not ship.

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0, model embeddinggemma (local). Searches run in a sandbox with no
  network ([`ww`](ww)), `TZ=Europe/Moscow`, on fresh copies of the benchmark stores `stores/<size>/wcat-3.10.11`. The
  originals are never written.
- wirecat `main` (3.10.15, 8dde8d7) with `@wirecat/cli-core` linked to the build under test:
  - before: cli-core `main` at 9772235 (3.12.0 plus #3667, #3649, #3660). So "before" here is the "after" row of
    ranking-faults, and its totals match it exactly.
  - after: the same plus this change.
- Queries:
  - **31 questions** (k01–k31): every distinct `wcat search` query the wcat-a and wcat-b agents ran in the scored
    sessions ([`queries.py`](queries.py)): 593 at 1x, 482 at 10x. The five unanswerable questions are skipped.
  - **16 dev questions** (u01–u08 at each size, the unseen set): every distinct search query the wcat-b and mem0-b
    agents ran ([`queries_unseen.py`](queries_unseen.py)): 62 at 1x, 49 at 10x, one unanswerable question skipped
    per size. Mem0's queries are included because the u01 case is one of them.
  - The held-out set (`heldout-2`) was not opened.
- Each query is replayed with `wcat search all <query> --json --limit 10` ([`replay.py`](replay.py)).
- Scores ([`score.py`](score.py), [`sim.py`](sim.py)): a query counts in **top 5** when any key record of its
  question is in the top 5, and at **#1** when one is first. **Recall@5** is the share of the question's key
  records in the top 5, averaged over queries.
- **The gate**, written down before the variants were compared: a question loses big when the count of its
  queries with a key in the top 5, or at #1, drops by max(2, 10 % of its queries), or its mean recall@5 drops by 0.05
  or more over 5 or more queries.

### How the variants were measured

Replaying every variant through the CLI would take about 40 minutes each. Instead:

1. One replay of today's code wrote, for each query, the per-source lists, each hit's cosine, how it was found
   (words, title, meaning), the person hits and the period, into the store copy. The hook is in
   [`exp-hooks.diff`](exp-hooks.diff); it never shipped.
2. [`sim.py`](sim.py) merges those lists offline under each variant, applies the person hits and the period rule as
   `search all` does, cuts the page to 10 and scores it. Checked against the CLI's own output: the simulated
   "before" matched the printed page for every query (593/593, 482/482, 62/62, 49/49; one 10x query is refused by wcat
   in both runs).
3. For the any-word retry, the same hook ran a second time with the retry on (`WCAT_EXP_ANY`, also in the diff) for
   the queries whose words lanes found nothing (185 + 39 at 1x, 176 + 15 at 10x). The simulator matched those
   pages too (185/185, 175/175 with output).
4. The variant that passed was then built for real and replayed end to end on all four sets.

Commands, from this folder (they use `/var/tmp/wcat-merge`: `h/` for these scripts, `stores/<size>` for the copies,
and a wirecat checkout whose `node_modules/@wirecat/cli-core` links to the cli-core build):

```sh
python3 queries.py 1x q1x.json; python3 queries_unseen.py 1x u1x.json        # and 10x
TAG=base WCAT_EXP_DUMP=/home/agent/dump ./run-all.sh                        # build with exp-hooks.diff applied
./run-any.sh                                                                # the any-word retry, same build
node discover.mjs q1x.json q10x.json u1x.json u10x.json > discover.json      # which queries are questions
./table.sh > table.txt                                                      # every variant, four sets
python3 look.py 10x u u01 "=Федор Логинов осень 2024 съемка товаров студия"  # one query's page, hit by hit
TAG=after ./run-all.sh                                                      # the shipped build
SIZE=1x python3 score.py runs/base-1x.jsonl runs/after-1x.jsonl
```

## Results

### The shipped variant, replayed end to end (`--limit 10`)

A hit that every word of the query found gains 0.05 over its cosine when the lists are merged. Each source's best
hit still goes first. A question (`search all` reads it with any of its words) gives no gain.

| Set | Run | Key in top 5 | Key at #1 | Mean recall@5 |
|---|---|---:|---:|---:|
| 31 questions, 1x, 593 queries | before (cli-core main) | 422 | 259 | 0.457 |
| | **after** | **435** | **273** | **0.479** |
| 31 questions, 10x, 482 queries | before | 270 | 190 | 0.389 |
| | **after** | **273** | **196** | **0.395** |
| 16 dev questions, 1x, 62 queries | before | 29 | 13 | 0.413 |
| | after | 29 | 13 | 0.413 |
| 16 dev questions, 10x, 49 queries | before | 27 | 20 | 0.389 |
| | after | 27 | 20 | 0.389 |

The real build printed exactly the page the simulator predicted for every query (593, 482, 62 and 49; the one 10x
query wcat refuses fails in both runs). On the dev questions no key record moved. No question loses big. The small losses under the gate, from the simulator's per-question table: 1x k07, k25 and k27
each lose one query at #1 (k27 also one in the top 5); 10x k10 loses three at #1 (22 → 19 of 32) and k16 one. The
largest gains: 1x k13 (top 5 11 → 16 of 28), k16 (10 → 13 of 21) and k10 (#1 9 → 13 of 28); 10x k17 (#1 14 → 17).

### Every variant tried (simulated, `--limit 10`)

Top 5 / #1 / recall@5, and the number of questions that lose big (1x / 10x / 1x dev / 10x dev). "any+" runs with the
any-word retry.

| Variant | 1x, 593 | 10x, 482 | 1x dev, 62 | 10x dev, 49 | Big losses |
|---|---|---|---|---|---|
| today: each source's best first, then cosine | 422 / 259 / 0.457 | 270 / 190 / 0.389 | 29 / 13 / 0.413 | 27 / 20 / 0.389 | |
| cosine alone, no head | 374 / 243 / 0.425 | 243 / 167 / 0.349 | 24 / 13 / 0.335 | 24 / 20 / 0.345 | 12 / 11 / 2 / 1 |
| head only within 0.05 of the best cosine | 382 / 258 / 0.433 | 248 / 186 / 0.357 | 24 / 14 / 0.335 | 25 / 20 / 0.366 | 9 / 7 / 2 / 1 |
| head only within 0.1 | 409 / 260 / 0.463 | 260 / 188 / 0.377 | 23 / 14 / 0.327 | 26 / 20 / 0.386 | 4 / 4 / 2 / 0 |
| head only for all-word hits or within 0.05; all-word hits first | 438 / 287 / 0.500 | 263 / 192 / 0.386 | 28 / 16 / 0.399 | 25 / 20 / 0.366 | 3 / 5 / 1 / 1 |
| reciprocal rank fusion of source rank and cosine rank, k = 3 | 415 / 259 / 0.465 | 258 / 181 / 0.374 | 25 / 14 / 0.337 | 28 / 20 / 0.389 | 3 / 5 / 2 / 1 |
| the same, k = 60 | 391 / 259 / 0.437 | 248 / 181 / 0.360 | 24 / 14 / 0.337 | 28 / 20 / 0.396 | 8 / 7 / 2 / 1 |
| cosine calibrated per source (minus half the source's best), with head | 418 / 246 / 0.433 | 269 / 176 / 0.392 | 30 / 12 / 0.418 | 30 / 18 / 0.420 | 5 / 2 / 0 / 0 |
| one score: cosine + 0.05 for words + 0.1 / (rank in source + 1) | 436 / 274 / 0.497 | 267 / 192 / 0.389 | 25 / 14 / 0.329 | 27 / 20 / 0.396 | 0 / 3 / 1 / 0 |
| head kept; inside it, word hits first | 422 / 286 / 0.457 | 271 / 195 / 0.390 | 29 / 15 / 0.413 | 27 / 20 / 0.389 | 1x k04, 10x k10 |
| head kept; word hits first everywhere | 441 / 286 / 0.485 | 270 / 195 / 0.393 | 29 / 15 / 0.407 | 27 / 20 / 0.389 | 1x k01, k04, 10x k10 |
| **head kept; all-word hits +0.05 (shipped)** | **435 / 273 / 0.479** | **273 / 196 / 0.395** | 29 / 13 / 0.413 | 27 / 20 / 0.389 | none |
| the same, +0.02 | 425 / 262 / 0.464 | 272 / 192 / 0.392 | same as today | same as today | none |
| the same, +0.04 | 432 / 269 / 0.475 | 273 / 196 / 0.395 | same | same | none |
| the same, +0.07 | 437 / 276 / 0.481 | 273 / 196 / 0.397 | same | same | 1x k27 |
| the same, +0.1 | 442 / 287 / 0.486 | 272 / 196 / 0.396 | same | same | 1x k27, 10x k10 |
| the same, +0.2 | 444 / 289 / 0.487 | 272 / 194 / 0.396 | same | same | 1x k04, 10x k10 |
| any+ today's merge | 439 / 255 / 0.478 | 272 / 185 / 0.401 | 27 / 13 / 0.375 | 27 / 18 / 0.400 | 1x k28, k31, u04; 10x k10, k11, k15, k30 |
| any+ today's merge, no head on a retried page | 419 / 259 / 0.460 | 259 / 190 / 0.364 | 28 / 13 / 0.384 | 26 / 20 / 0.386 | 1x u04, 10x k08 |
| any+ shipped merge | 452 / 269 / 0.500 | 275 / 191 / 0.407 | 27 / 13 / 0.375 | 27 / 18 / 0.400 | 1x k07, k25, k27, k28, k31, u04; 10x k10, k11, k15, k30 |
| any+ shipped merge, no head on a retried page | 432 / 273 / 0.482 | 262 / 196 / 0.370 | 28 / 13 / 0.384 | 26 / 20 / 0.386 | 1x u04, 10x k08 |

The full output, with every big loss named, is in [`table.txt`](table.txt).

## What it showed

- **The "best hit of each source first" rule is worth keeping.** Every variant that weakened it lost questions.
  The typical case is a key record that the words lanes found and meaning scored low: at 1x u08, «Белоусов бронь
  корта» finds the booking mail by every word, but its cosine is 0.181 against 0.43 for the best note. Only the head
  slot puts it at #3. Cosines of different sources are not on the same scale: a mail is embedded by thread, a
  message with a header line.
- **Matching every word is evidence the cosine misses.** A small gain for such hits raised all three totals at
  both sizes. Larger gains (0.07 and up) start to push a much better meaning hit down: at 1x k04 the key mail has
  cosine 0.618 but lacks one query word, and a note that holds every word (0.501) passes it from +0.2 on.
- **A question's word hits get no gain.** A question is searched by any of its words, so a hit by one word is
  weak. Only 56 of the 1,186 replayed queries are read as questions; most agents type lists of key words.
- **The any-word retry was rejected again, under every merge.** On today's main it costs 4 keys at #1 at 1x and
  5 at 10x (the ranking-faults page measured 16 on an earlier build). Under every merge it loses whole questions:
  at 1x u04 its one-word hits (cosine 0.236) take the head of the message list, and the key (cosine 0.374, the best
  on the page) falls from #1 to #5. With no head on a retried page, the retry instead loses the key records that
  only the head kept on the page (10x k08).
- **u01 at 10x is not fixed, and its cause is not length.** All 15 hits there are found by meaning only, so no merge
  rule can move the key. The key message is 54 characters. Seven of the eleven hits above it are chat messages of
  59–205 characters, three are mails and one is a note. Its cosine (0.557) is simply lower than theirs (up to
  0.653). The ranking-faults page said it lost "to long mails"; on the dumped lists it loses mostly to other short
  messages. Length was checked on this query only, not across the set, so a length correction was not built.

## What was not measured

- Agent scores with the new merge: this replays the agents' old queries.
- Length as a factor across all queries: the dump holds the excerpt length, which is capped, not the embedded text.
- Latency: the gain is one addition per hit, inside the merge.
- Other commands: `search tracker` also calls `oneList` but keeps today's order.
- Real stores, and the held-out set.
