# Word starts from 3 letters, and 1–2 letter queries: speed before and after

Measured 2026-11-29 for package P2 of the cli-core search parity work
([cli-core#3492](https://github.com/WireCatLabs/cli-core/pull/3492)).

## Why we ran it

The owner wants every entity searched the same way. Desktop's Ctrl+K should find «Anastasia» after `ana`. Before
this change the engines followed four rules: messages, mail, tracker and deals matched a word's start from 4 letters,
CRM files and posts from 3, notes, documents and events never. A 1–2 letter query matched only whole words in
messages, and `notes list` refused it.

P2 makes one rule. A word of 3 letters or more also finds the words it begins. A word that is the whole query starts
words at any length, so `an`, `and` and `andr` all find «Andrew». Inside a longer query a function word (`for`, `the`,
`для`) and a 1–2 letter word stay whole. `--exact` keeps whole words only.

The question: what does that cost? FTS5 keeps a `prefix='3'` index on the word tables, so 3-letter starts read an
index of their own. 1–2 letter starts have no index and walk every word that begins so. The numbers decide whether
1–2 letters need a cap before Desktop types them on every key.

The search-all p95 bench of package P3 was not published yet, so this page is P2's own before and after.

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe, Linux 7.0, Node 24.19.0 (`node:sqlite`). Other agent sessions
  ran on the same machine, so the numbers vary by a few milliseconds.
- Data: synthetic only. 100,000 messages from cli-core's own generator (`bench/search/gen.ts 100000`, seed 42: Russian,
  Spanish and English words plus made-up ones, 143,516 distinct words), loaded through the real store
  (`bench/search/store.ts build 100000`). The script adds 3,000 documents of 20 messages' text each.
- Builds: cli-core `main` at `349f491ac` (before) and branch `feat/search-word-starts-p2` at `6d1d51c52` (after),
  each built with `pnpm build`. Each ran on its own copy of the same store file, with a throwaway HOME and
  `DBUS_SESSION_BUS_ADDRESS=disabled:`.
- The script fills the word indexes (`fillSearchIndex`) and drains the notes index before it times anything, so the
  first searches do not pay for indexing. Each query: one first run, then 20 timed runs; p50 and p95 of those 20, and
  the hits (limit 20). Every query is typed alone, the Ctrl+K case.

```sh
cd <cli-core>/bench/search && node gen.ts 100000 && node store.ts build 100000   # into $SEARCHBENCH_DATA
cp "$SEARCHBENCH_DATA/store-100000-node/messages.db" before.db
node bench.mjs <cli-core main, built> before.db before > before.md
node bench.mjs <cli-core branch, built> after.db after > after.md
```

Script: [bench.mjs](bench.mjs). Full rows: [before.md](before.md), [after.md](after.md).

## Results

p50 in milliseconds, before → after: the median over the queries of each group. "Full" counts the queries that
filled the page of 20.

| group (queries) | messages p50 | messages full pages | notes p50 | notes full pages |
|---|---|---|---|---|
| 3 letters (10: `val`, `ква`, `док`, `при`…) | 3.7 → 12.6 | 5 → 9 of 10 | 14.3 → 23.0 | 8 → 9 of 10 |
| 1–2 letters (5: `a`, `an`, `ко`, `pa`, `в`) | 3.0 → 26.0 | 2 → 5 of 5 | 15.3 → 40.4 | 5 → 5 of 5 |
| function words (4: `and`, `for`, `для`, `the`) | 6.0 → 7.5 | 2 → 3 of 4 | 11.6 → 13.9 | 1 → 2 of 4 |
| 4+ letters (5) | 5.5 → 5.5 | same hits | 12.8 → 17.0 | 3 → 4 of 5 |
| `--exact`, each group | within ±1.5 ms of before | same hits | within ±1.7 ms | same hits |

The slowest rows after the change:

| query | before p50 / p95 | after p50 / p95 |
|---|---|---|
| messages `в` (1 letter; 44,242 messages hold a word starting with it) | 2.6 / 4.8 (0 hits) | 141.5 / 148.0 (20 hits) |
| messages `при` (a function word, alone) | 3.7 / 7.2 (0 hits) | 111.5 / 138.0 (20 hits) |
| messages `a` | 3.0 / 9.6 (0 hits) | 59.9 / 95.6 (20 hits) |
| notes `в` | 15.2 / 26.8 | 58.9 / 66.0 |

Notes found 1–2 letters before too, through the title tier, which matches any piece of a title (package P1 changes
that tier).

## What it showed

- `--exact` did not change: no widening reaches it.
- Most 3-letter starts cost a few milliseconds more, because the word tables keep a `prefix='3'` index. A start that
  begins words in a large share of messages costs more: `при` took 111 ms.
- A 1–2 letter start has no index and costs in proportion to the messages it matches: `в` begins words in 44% of the
  synthetic messages and took 141 ms at 100,000 messages. In a side check, ordering newest first instead of by rank
  saved only about 20%, so the cost is in reading the matches, not in ranking them.
- At 1M messages a 1-letter query would likely take over a second. That is an estimate from the 100k numbers, not a
  measurement. A typing mode needs a cap for short and very common starts, for example the newest N messages.

## Not measured

- Mail, events, tracker, deals, CRM files and posts: they share the same word compilers, but were not timed.
- File names and file text: the synthetic store has no attachments. `attachment_words` has no `prefix='3'` index.
- 1M messages, a cold OS cache, and the owner's store.
