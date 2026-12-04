# A person's full name in the query: take it out of the meaning search?

Measured 2026-12-04 on wirecat 3.10.18 with cli-core `main` 3.12.2. Synthetic stores only, with no real message and no
account. The method and stores are those of [remaining-dev-losses](../remaining-dev-losses/README.md).

## Why we ran it

On the dev set at 10x, wcat loses question u01. The answer is a short chat message that names the person by first
name only. On Mem0's query `Федор Логинов осень 2024 съемка товаров студия` it ranks #12. Without the surname it
ranks #1. Each message is embedded under a header line with its chat, sender and day (cli-core
`src/services/embeddings-maintenance.ts`, `messagePassage`). So a query that holds a full name pulls up that person's
own messages by meaning.

The last page did not build a fix. Leaving the name out could hurt questions about what that person said, where
their own messages are the answer.

The question: does taking the full name out of the meaning query help `wcat search all` overall, at both store
sizes, without losing those questions? The decision it feeds: build it in cli-core, or drop the idea.

The merge rule was written down before any variant replay ([GATE.md](GATE.md)):

1. On each of the four sets, no total (key in top 5, key at #1, recall@5) falls.
2. Key in top 5 rises on the dev set at 1x or at 10x.
3. No question loses big (the merge-sources gate, word for word).
4. No question type loses more than max(2, 10 % of its queries). On the queries that hold a full name, top 5 and #1
   do not fall. On those whose key record was sent by the named person, top 5 does not fall.

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0, embeddinggemma (local).
- Searches run in a sandbox with no network ([`ww`](ww)), `TZ=Europe/Moscow`. Each run has fresh copies of the
  benchmark stores `stores/<size>/wcat-3.10.17`. The originals are never written.
- wirecat `main` (3.10.18, dd64263d), linked to a build of cli-core `main` (ff6f05629, 3.12.2) plus an experiment hook
  ([`exp-name.diff`](exp-name.diff), never shipped). The hook is off for the baseline, so all three runs use one build.
- Queries: every distinct search query the agents ran, the same sets as the last page. The 31 questions give 593
  queries at 1x and 482 at 10x ([`queries.py`](../merge-sources/queries.py)). The dev set gives 69 and 60
  ([`queries_unseen.py`](../remaining-dev-losses/queries_unseen.py)). Unanswerable questions are skipped. The held-out
  set was not opened.
- Each query is replayed with `wcat search all <query> --json --limit 10` ([`run-all.sh`](run-all.sh),
  [`replay.py`](../merge-sources/replay.py)). [`gate.py`](gate.py) scores the runs and checks the rule.
- A full name is a person's name of 2 or 3 words, every word of which is in the query. 52, 59, 22 and 25 queries of
  the four sets hold one. For 20, 17, 8 and 6 of them, a key record was sent by that person (chat messages only, mail senders not
  checked).

### The variants

Both change only the text the meaning lane of messages and mail embeds. The words lanes and the named person's chat
hits stay as they are. Both were fixed before any variant total was seen.

- **V1, surname out:** the query is embedded with the name's other words removed and the given name kept. Mem0's u01
  query becomes `Федор осень 2024 съемка товаров студия`.
- **V2, name out:** every word of the name is removed. The query becomes `осень 2024 съемка товаров студия`.

## Results

The baseline reproduces the last page exactly.

| Set | Queries | Baseline top 5 / #1 / recall@5 | V1 | V2 |
|---|---:|---:|---:|---:|
| 31 questions, 1x | 593 | 435 / 273 / 0.479 | 433 / 270 / 0.482 | 425 / 261 / 0.473 |
| 31 questions, 10x | 482 | 268 / 196 / 0.390 | 266 / 194 / 0.387 | 261 / 191 / 0.386 |
| dev, 1x | 69 | 28 / 13 / 0.389 | 27 / 13 / 0.374 | 23 / 12 / 0.316 |
| dev, 10x | 60 | 29 / 22 / 0.340 | 31 / 24 / 0.371 | 31 / 22 / 0.374 |

The queries that hold a full name (top 5 / #1):

| Subset | Set | Queries | Baseline | V1 | V2 |
|---|---|---:|---:|---:|---:|
| all full-name queries | 1x | 52 | 42 / 34 | 40 / 31 | 32 / 22 |
| | 10x | 59 | 29 / 18 | 27 / 16 | 22 / 13 |
| | dev 1x | 22 | 8 / 1 | 7 / 1 | 3 / 0 |
| | dev 10x | 25 | 11 / 10 | 13 / 12 | 13 / 10 |
| key sent by the named person | 1x | 20 | 19 / 17 | 16 / 11 | 8 / 3 |
| | 10x | 17 | 10 / 8 | 8 / 4 | 3 / 1 |
| | dev 1x | 8 | 5 / 1 | 4 / 1 | 0 / 0 |
| | dev 10x | 6 | 6 / 6 | 6 / 6 | 6 / 5 |

The questions that moved, V1 (top 5, #1):

- Gains: dev 10x u01 2 → 4 and 0 → 2 (of 28 queries). Mem0's query moves from below the page to #1. 1x k11 17 → 19
  at #1, k14 9 → 10 in top 5, 10x k24 and k29 one more at #1.
- Losses: 1x k07 24 → 21 and 15 → 9 (39 queries). 10x k30 17 → 16 and 12 → 9, k28 4 → 3. Dev 1x u04 7 → 6.
- In k07 the answer is the named person's own messages. `Степан Белов` alone had the key at #1. Embedded as `Степан`,
  the key leaves the page.

The gate:

- **V1 fails** clauses 1, 3 and 4. Totals fall on three of the four sets. k07, k30 and u04 lose big. Both full-name
  subsets fall at 1x, 10x and dev 1x.
- **V2 fails** the same clauses, by more. It also loses 11 of 102 queries of the nearname type, and k31 at 1x.

## Decision

Neither variant merges. No cli-core change was made.

## What it showed

- **The name pulls both ways, as the last page feared.** It hides a message that only mentions the person, and it
  finds a message the person sent. Removing the surname wins the first case (u01) and loses the second (k07, k30,
  u04). Removing the whole name loses more.
- **The name hurts when someone else sent the answer, and helps when the person did.** On the dev set the whole gain
  is u01. Over the 31 questions, small gains on k09, k11, k14, k24 and k29 do not cover the losses on k07, k30 and
  k28. None of the gaining questions has a chat key sent by the named person. The losing questions k07, k28, k30 and
  u04 all do. The losses fall on three of the four sets.
- **u01 stays a ranking loss.** An untested idea for a later round: rank by both texts, with and without the name,
  and keep each hit's better score. It needs its own rule before any replay. Embedding messages without the sender
  would need a re-embed of every store, and would likely lose the same own-message questions. That is inferred, not
  measured.

## Not measured

- Agent sessions: the replay uses the queries agents already typed. A change could also change what they type.
- A variant that keeps both scores, or embeds messages without the sender line.
- Mem0's ranks for these queries.
- The held-out set.

## Reproduce

From a folder that holds these files and `replay.py`, `score.py`, `queries.py` (merge-sources) and
`queries_unseen.py` (remaining-dev-losses), with a wirecat checkout whose `node_modules/@wirecat/cli-core` links to
cli-core `main` with [`exp-name.diff`](exp-name.diff) applied:

```sh
python3 queries.py 1x q1x.json && python3 queries_unseen.py 1x u1x.json   # and 10x
TAG=base ./run-all.sh
TAG=v1 WCAT_EXP_NAME=v1 ./run-all.sh
TAG=v2 WCAT_EXP_NAME=v2 ./run-all.sh
python3 gate.py base v1
python3 gate.py base v2
WCAT_EXP_NAME=v1 WCAT_EXP_NAME_LOG=1 ./rank.sh 10x "Федор Логинов осень 2024 съемка товаров студия"
```
