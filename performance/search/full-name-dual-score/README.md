# A full name in the query: score each hit with and without the name?

Measured 2026-12-04 on wirecat 3.10.18 with cli-core `main` 3.12.2 (3dd34b5d4). Synthetic stores only, with no real
message and no account. The method, stores and query sets are those of [full-name-query](../full-name-query/README.md).

## Why we ran it

On the dev set at 10x, wcat loses question u01. The answer is a short chat message that names the person by first
name only. On Mem0's query `Федор Логинов осень 2024 съемка товаров студия` it ranks #12. Each message is embedded
under a header line with its chat, sender and day, so a full name in the query pulls up that person's own messages.

The last round took the name out of the meaning query. That fixed u01 but lost the questions whose answer is the named
person's own messages, so nothing was built. It left one untested idea: embed both texts, the query with the name and
without it, and let each hit keep its better score. The name would still help when that person sent the answer, and
the text without it could lift a message that only mentions them.

The question: does keeping the better of the two scores lift u01 and the dev set without losing anything? The
decision it feeds: build it in cli-core, or drop the idea.

The merge rule was written down and committed before any replay ([GATE.md](GATE.md)). Clauses 1 to 4 are the last
round's, word for word:

1. On each of the four sets, no total (key in top 5, key at #1, recall@5) falls.
2. Key in top 5 rises on the dev set at 1x or at 10x.
3. No question loses big (the merge-sources gate, word for word).
4. No question type loses more than max(2, 10 % of its queries). On the queries that hold a full name, top 5 and #1
   do not fall. On those whose key record was sent by the named person, top 5 does not fall.
5. New: on those whose key record was sent by the named person, top 5, #1 and recall@5 do not fall on any set.

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0, embeddinggemma (local).
- Searches run in a sandbox with no network ([`ww`](ww)), `TZ=Europe/Moscow`. Each run has fresh copies of the
  benchmark stores `stores/<size>/wcat-3.10.17`. The originals are never written.
- wirecat `main` (3.10.18), linked to a build of cli-core `main` (3dd34b5d4) plus the variant
  ([`dual-score.diff`](dual-score.diff), never shipped), switched by `WCAT_EXP_DUAL=on`. The switch is off for the
  baseline, so both runs use one build.
- Queries: every distinct search query the agents ran. The 31 questions give 593 queries at 1x and 482 at 10x
  ([`queries.py`](../merge-sources/queries.py)). The dev set now gives 71 and 64
  ([`queries_unseen.py`](../remaining-dev-losses/queries_unseen.py)). Last round it gave 69 and 60. More dev sessions
  ran since, and the gate notes this before the replay. Unanswerable questions are skipped. The held-out set was not
  opened.
- Each query is replayed with `wcat search all <query> --json --limit 10` ([`run-all.sh`](run-all.sh),
  [`replay.py`](../merge-sources/replay.py)). [`gate.py`](gate.py) scores the runs and checks the five clauses.
- One query per 10x run fails the same way in both runs: the agent typed a date range wcat rejects.

### The variant

**D, dual score.** When the meaning text holds a known person's full name (a name of 2 or 3 words, every word in the
query), the meaning lane of messages and mail embeds two texts: the query as it is, and the query with every word of
the name removed. Each record is scored against both and keeps the higher cosine. Words lanes, the named person's chat
hits and the notes lane are unchanged. Queries without a full name are unchanged. The variant was fixed before any
replay.

## Results

The baseline reproduces the last round on the 31 questions exactly (435 / 273 / 0.479 and 268 / 196 / 0.390).

| Set | Queries | Baseline top 5 / #1 / recall@5 | D |
|---|---:|---:|---:|
| 31 questions, 1x | 593 | 435 / 273 / 0.479 | 435 / 273 / 0.478 |
| 31 questions, 10x | 482 | 268 / 196 / 0.390 | 268 / 197 / 0.393 |
| dev, 1x | 71 | 29 / 13 / 0.392 | 29 / 13 / 0.392 |
| dev, 10x | 64 | 31 / 24 / 0.342 | 31 / 24 / 0.342 |

The queries that hold a full name (top 5 / #1):

| Subset | Set | Queries | Baseline | D |
|---|---|---:|---:|---:|
| all full-name queries | 1x | 52 | 42 / 34 | 42 / 34 |
| | 10x | 59 | 29 / 18 | 29 / 19 |
| | dev 1x | 23 | 9 / 1 | 9 / 1 |
| | dev 10x | 26 | 11 / 10 | 11 / 10 |
| key sent by the named person | 1x | 20 | 19 / 17 | 19 / 17 |
| | 10x | 17 | 10 / 8 | 10 / 8 |
| | dev 1x | 8 | 5 / 1 | 5 / 1 |
| | dev 10x | 6 | 6 / 6 | 6 / 6 |

Two questions moved, none by much:

- 1x k07 (39 queries): top 5 and #1 the same, recall@5 0.321 → 0.308. Fewer of its key records reach the top 5.
  It is a question whose answer is the named person's own messages.
- 10x k24 (26 queries): #1 21 → 22, recall@5 0.808 → 0.865.

No question type moved.

The gate:

- **D fails** clauses 1, 2 and 5. Recall@5 falls on the 31 questions at 1x (0.479 → 0.478). The dev set does not
  rise at either size. On the named-sender queries at 1x, recall@5 falls 0.450 → 0.425.

## Decision

D does not merge. No cli-core change was made.

## What it showed

- **Keeping the better score cannot lift u01.** We logged the meaning lane's cosines for Mem0's u01 query at 10x.
  With the name, the top three messages score 0.653, 0.641 and 0.617, and the cancel is #8 at 0.557. Without the
  name, the cancel is #1 at 0.539. Its best score, 0.557, is still below the named person's own messages, which keep
  their high scores from the text with the name. So the cancel stays at #12 on the page.
- **Cosines of two query texts are not on one scale.** On the u01 query, the text with the full name gets higher
  cosines (top 0.653 against 0.539). Taking the maximum lets the name's hits keep their lead, so the text without the
  name adds almost nothing. The near-zero change on all four sets fits that. It was checked on this one query only. Comparing the two texts by rank instead of by cosine is untested.
- **The name pulls both ways, and this round did not split the two cases.** u01 still needs a way to tell "the person
  sent it" from "the person is mentioned" before the scores are merged.

## Not measured

- Agent sessions: the replay uses the queries agents already typed.
- Merging the two texts by rank (each text's own ranking fused) instead of by cosine.
- The same with the given name kept in the second text (the V1 text of the last round).
- Mem0's ranks for these queries.
- The held-out set.

## Reproduce

From a folder that holds these files and `replay.py`, `score.py`, `queries.py` (merge-sources) and
`queries_unseen.py` (remaining-dev-losses), with a wirecat checkout whose `node_modules/@wirecat/cli-core` links to
cli-core `main` with [`dual-score.diff`](dual-score.diff) applied (build wirecat against the npm cli-core first, then
swap the link, or TypeScript rejects the linked types):

```sh
python3 queries.py 1x q1x.json && python3 queries_unseen.py 1x u1x.json   # and 10x
TAG=base sh run-all.sh
TAG=dual WCAT_EXP_DUAL=on sh run-all.sh
python3 gate.py base dual
```
