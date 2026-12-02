# Search a message with its chat, sender and date

Measured 2026-12-02 for [cli-core #3606](https://github.com/WireCatLabs/cli-core/pull/3606) and
[wirecat #993](https://github.com/WireCatLabs/wirecat/pull/993). Synthetic stores only; no real message or account.

## Why we ran it

In the wcat benchmark against Mem0 (synthetic stores of 1,428 and 14,922 records), agents with wcat missed answers
whose topic is only in the chat's title, the sender's name or the date. "Итоговый декабрьский реестр выплат авторам"
did not find "Итоговый реестр уйдёт в банк" in the chat «Выплаты авторам». At the larger store, the wcat agent's Pass@5 with sources fell
from 22.7 to 14.0, mostly because the key record was not in the top hits or its compact line hid the answer.

The question: does matching a message's chat title, sender and local date, by words and by meaning, bring the key
records into the top 5 without pushing other answers out? And does the compact line now show the answer? It decided
whether #3606 ships with the message header in its embeddings.

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0. Model embeddinggemma (local). Searches run in a sandbox with no
  network ([`ww`](ww)), on copies of the benchmark stores; the originals are never written.
- Stores: the benchmark's synthetic 1x store (1,428 records, 708 of them messages) and 10x store (8,598 messages,
  5,782 mail, 542 documents). Five unanswerable questions are skipped.
- Queries, replayed with `wcat search all <query> --json --limit 10`:
  - 1x: 225 queries the agents ran in the Mem0 comparison.
  - 10x: 387 distinct queries the wcat agents ran in the 10x benchmark sessions ([`q10x.py`](q10x.py)).
- Before: wcat 3.10.8 (cli-core 3.8.x). At 1x it returns the same refs as cli-core main for all 225 queries.
- After: wcat built against cli-core #3606, after `tg <profile> conversations embed` re-embedded every message with
  its new header (`<chat title> · <sender> · <YYYY-MM-DD>` above the text).
- Commands, from this folder:

```sh
SIZE=10x QUERIES=q10x.json WHOME=<store copy> python3 replay.py before.jsonl
SIZE=10x QUERIES=q10x.json WHOME=<re-embedded copy> WDEV=1 MEMO=<wirecat checkout> python3 replay.py after.jsonl
SIZE=10x python3 score.py before.jsonl after.jsonl
WHOME=<copy> python3 compact.py after.jsonl compact.jsonl
```

## Results

A query counts as a hit when any key record of its question is in the top 5. Recall@5 is the share of a question's
key records in the top 5, averaged over queries.

| Store | Run | Hit in top 5 | Key record at #1 | Mean recall@5 |
|---|---|---:|---:|---:|
| 1x, 225 queries | before | 162 | 91 | 0.493 |
| 1x | words only (title, sender, date at query time) | 163 | 91 | 0.497 |
| 1x | words + header in embeddings | **179** | **107** | **0.534** |
| 1x | words + title only in embeddings (rejected) | 174 | 113 | 0.533 |
| 10x, 387 queries | before | 149 | 79 | 0.259 |
| 10x | words + header in embeddings | **200** | **132** | **0.346** |

The compact line, for the 17 questions whose answer has a fixed value (an amount, a percentage, a place): of the
key records found in the top 5 at 10x, the line showed the value for 47 of 61 before and 89 of 93 after. The excerpt
now starts where the most query words are, not at the first line.

## What it showed

- Most of the gain comes from the meaning lane. The words alone found one more query at 1x; the header in each
  message's vector found 17 more at 1x and 51 more at 10x.
- The title-only header ranked more key records first but found fewer in the top 5, and lost one question (k07)
  that the full header gains. The full header shipped.
- Some questions got worse:
  - k08 at both sizes: 6 → 5 of 7 queries at 1x, 8 → 5 of 12 at 10x. Its key record is a mail; message cosines
    rise and push it below the messages when the lanes are merged.
  - k12 23 → 22 of 23 at 1x; k04 1 → 0 of 32, k15 15 → 14 of 16 and a small recall drop for k27 at 10x.
- The 4 compact lines that still hide the value hold records whose answer word is not in the query, so the excerpt
  centres on other words. Their line ends with `…`, which the skill tells the agent to open.

## What was not measured

- Agent scores with the new search and skill: this replays the agents' old queries, it does not rerun the agents.
- Whether 10x "before" equals cli-core main (checked at 1x only).
- Latency. The context words add a lookup per query word in the chat and people name indexes; not timed.
- Real stores: the re-embed cost there. At 10x, 8,598 messages took 19 runs of 400 and about 5 minutes of CPU.
