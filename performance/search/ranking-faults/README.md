# Three ranking faults in `search all`: a month, a recipient, a short message

Measured 2026-12-03 for [cli-core #3667](https://github.com/WireCatLabs/cli-core/pull/3667). Synthetic stores only;
no real message or account. Same method as [context-fields](../context-fields/README.md).

## Why we ran it

An analysis of the wcat-vs-Mem0 benchmark's unseen questions found three ranking faults in wcat 3.10.11:

1. **A month in the question beat relevance.** «…бронь корта в «Ракетке» вроде на август…»: every top-10 hit was
   dated August. The key mail was written on 5 June and fell to #12. Without the month it ranked #3. The month said
   when the booking happens, not when the mail was written.
2. **A person's name found that person's own posts.** A mail the owner sent to Арсений could not be found by «Арсений».
   «Арсений Белоусов бронь корта Ракетка» did not have it in the top 50.
3. **On one identical query, Mem0 ranked a short chat message #1 and wcat #12.** «Федор Логинов осень 2024 съемка
   товаров студия» (10x u01). The cause was unknown.

The question: do the fixes bring these key records up without pushing other answers out? The date questions were the
main risk, since they gain from the month boost. The rule: a change that lowers the totals is not merged.

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0, model embeddinggemma (local). Searches run in a sandbox with no
  network ([`ww`](ww)), `TZ=Europe/Moscow` as in the sessions, on copies of the benchmark stores
  `stores/<size>/wcat-3.10.11`. The originals are never written.
- wirecat 3.10.15 (wirecat `main`), with `@wirecat/cli-core` linked to the build under test:
  - before: cli-core `main` at 3.12.0 (2aec812);
  - after: the same plus #3667.
  - wirecat `main` pins cli-core 3.10.5. With 3.12, one shared-contract check failed because one help text lists the
    skill names in another order. This harness ran with that check off; the search paths do not touch it.
- Queries: every distinct `wcat search` query that wcat-a and wcat-b agents ran on the 31 questions. They come from
  the scored sessions only: trials, repeat-1…5 and `wcat-3111-<size>`. Asides, canaries and retests are left out
  ([`queries.py`](queries.py)). The five unanswerable questions are skipped. That leaves 593 queries at 1x and 482 at
  10x. Each is replayed with `wcat search all <query> --json --limit 10` ([`replay.py`](replay.py)). The held-out set
  was not opened.
- Scoring ([`score.py`](score.py)):
  - A query counts as a hit when any key record of its question is in the top 5.
  - Recall@5 is the share of a question's key records in the top 5, averaged over queries.
  - "Dated" queries name a month or a date, or belong to a temporal question: 151 at 1x, 97 at 10x.
- Commands, from this folder:

```sh
python3 queries.py 1x q1x.json
SIZE=1x QUERIES=q1x.json WHOME=<store copy> MEMO=<wirecat package with cli-core linked> python3 replay.py before-1x.jsonl
SIZE=1x python3 score.py before-1x.jsonl after-1x.jsonl          # SUBSET=dated for the dated queries
WHOME=<copy> MEMO=<package> LIMIT=50 python3 probe.py 1x <key ref> "<query>"   # one key record's rank
```

The `WCAT_EXP_*` variables in `ww` drove switches that existed only in the experimental builds: the boost value
and the fault 3 fallback. No released code reads them.

## Results

### All agent queries (`--limit 10`)

| Store | Run | Key in top 5 | Key at #1 | Mean recall@5 |
|---|---|---:|---:|---:|
| 1x, 593 queries | before (cli-core main) | 415 | 245 | 0.450 |
| 1x | **after (#3667)** | **422** | **259** | **0.457** |
| 1x | #3667 + fault 3 fallback (rejected) | 423 | 243 | 0.456 |
| 10x, 482 queries | before | 263 | 181 | 0.376 |
| 10x | **after (#3667)** | **270** | **190** | **0.389** |
| 10x | #3667 + fault 3 fallback (rejected) | 267 | 174 | 0.391 |

The fallback rows ran with a period gain of 0.02. The same build without the fallback, also at 0.02, gave exactly
the #3667 totals at both sizes.

With #3667, no question lost a hit or recall at either size. The gains are 1x k07 (18 → 24 of 39 queries), k12 and
k15; 10x k08 (5 → 10 of 13) and k15 (24 → 26 of 26). One 10x query fails the same way in both runs: the agent typed
a date range wcat refuses.

### Date and temporal queries

The period gain, swept over the dated queries with faults 2 and 3 switched on (`--limit 10`):

| Gain | 1x top 5 / #1 / recall@5 (151) | 10x top 5 / #1 / recall@5 (97) |
|---|---|---|
| before (cli-core main, 0.5) | 116 / 82 / 0.470 | 69 / 51 / 0.423 |
| 0.5 | 115 / 81 / 0.469 | 65 / 48 / 0.407 |
| 0.1 | 122 / 86 / 0.493 | 74 / 50 / 0.485 |
| 0.05 | 122 / 86 / 0.493 | 74 / 50 / 0.485 |
| 0.02 | 122 / 92 / 0.495 | 74 / 58 / 0.485 |
| 0 | 122 / 93 / 0.495 | 74 / 58 / 0.485 |
| **0.015 (#3667, fallback off)** | **123 / 96 / 0.495** | **76 / 60 / 0.490** |

At `--limit 50`, the best key-record rank of each dated query (before → after):

- 1x: 22 queries better, 0 worse, 129 the same.
- 10x: 14 better, 0 worse, 83 the same.

The temporal questions (1x k10, k12, k15; 10x k15, k16, k17) lose nothing.

### The three cases (`--limit 50`, key record's rank)

| Query | Before | After |
|---|---:|---:|
| 1x u08, the full question with «вроде на август» | 12 | 4 |
| 1x u08, the same without the month | 3 | 3 |
| 1x «Арсений Белоусов бронь корта Ракетка» | absent | 3 |
| 1x «Арсений подтвердил бронь корта Ракетка» | absent | 3 |
| 10x u01 «Федор Логинов осень 2024 съемка товаров студия» | 12 | 12 (not fixed) |

## What it showed

- **Fault 1, the month.** The boost was +0.5 on a `1 - rank/100` scale (`cli-core:src/services/search-all-rank.ts`,
  `insidePeriodFirst`). So any hit inside the named period passed up to 50 better ones. On these agent queries,
  every lower gain scored better than 0.5, and 0 scored best. #3667 uses 0.015: a hit inside the period passes only
  the hit right above it. A month word also matches a message's date as a word (`datesNamed`), already weighted
  below the message's own words. That stays.
- **Fault 2, recipients.** `placesOf` (`cli-core:src/store/sqlite/context-words.ts`) matched a name word against the
  sender's identity only. #3667 adds mail recipients' identities under the same rule: the mail's own text must hold
  another query word. This needs no reindex and no re-embed. Recipients are still not in the mail's vector.
- **Fault 3, the short message: cause found, not fixed.**
  - «Федор Логинов осень 2024 съемка товаров студия» is a list of key words, not a question, so every word is
    required. No record holds «Логинов», «осень» and the rest together, so the words lane finds nothing: all 15 hits
    show `found_by: ["meaning"]`.
  - The page is then in cosine order alone (`oneList`). There the 9-word cancel message loses to long mails on the
    topic.
  - A fallback was tried: when meaning alone filled the page, search again with any word. It moved u01 from #12 to
    #2. But it lowered the key-at-#1 count by 16 at 1x and 16 at 10x (rows above). The any-word lanes bring one-word
    hits, such as an «ок» reply to Богдан Аксёнов. `oneList` puts each source's best hit first, so such a hit takes a
    head slot above a strong meaning hit: many keys went from #1 to #4.
  - Keeping only the any-word hits that meaning also found still moved such keys from #1 to #3. Both versions were
    dropped.
  - The next step is the per-source head rule in `oneList`, which is a wider ranking change and needs its own study.

## What was not measured

- Agent scores with the new search: this replays the agents' old queries; it does not rerun the agents.
- The held-out set (`heldout-2`): not opened.
- Latency: both fixes add no lookup beyond one subquery on `email_recipients` for queries whose word names a person.
- Real stores.
