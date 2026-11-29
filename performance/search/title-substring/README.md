# A piece inside any title: a trigram index per title column

Measured 2026-11-29 for cli-core store version 81 (search parity package P1).

## Why we ran it

The owner typed `miner` in Desktop's Documents page and missed a file called `AsicMinerValue`. The owner then ruled
that a 3+ letter piece inside any title or name must match, ranked below whole-word hits. Today only chat titles,
people's names and the notes title tier can do that. The notes tier also matched any substring of any length, so
`a` and `an` found "Plan" and ranked it first.

The questions:

- Is a plain scan of every title fast enough, or does the store need an index?
- What does a trigram index per title column cost in disk, migration time and writes on the owner's store?
- With the index in, what do the four changed commands find and how fast are they?

The answer fed cli-core's store version 81: one external-content trigram FTS5 table per title column, kept by
triggers and built by `'rebuild'` inside the migration.

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node 24.19.0 (`node:sqlite`, SQLite 3.53.3). The machine ran other work at the
  same time, so single numbers move by a few milliseconds.
- **Owner's store:** opened with `mode=ro` through `ATTACH`, so nothing was written to it. The indexes were built in
  a scratch file beside the script and deleted after. They are copies that keep no text, with the same columns and the same
  `trigram` tokenizer as version 81: the index pages are the same, and only the copy step differs from `'rebuild'`.
  Totals only. The five query pieces are 3 to 6 letters, Latin and Cyrillic, and are not named here.
- **Synthetic store:** [`synthetic-bench.test.ts`](synthetic-bench.test.ts) is a cli-core-side harness: unlike the
  other harnesses here it imports cli-core's services from source, because `search notes`, `documents list` and
  `search events` are timed below the CLI's process start. It makes 3,000 documents and 3,000 calendar
  events with made-up camel-case titles, a third of them with a Cyrillic word (`отчёт`, `ёлка`). It runs 15
  three-letter word starts and 15 pieces inside words, 10 warm runs each, with no meaning model. It ran once on
  cli-core `main` at `349f491ac` (before) and once on `feat/title-trigrams` (after).

Commands:

```sh
# Owner's store, read-only; the scratch file is deleted at the end
node owner-store.mjs ~/.local/share/WireCat/wirecat.db /tmp/title-trigrams-scratch.db <piece,piece,...>

# Synthetic: copy the test into a cli-core checkout's src/, then
P1_BENCH_OUT=/tmp/p1-bench.json DBUS_SESSION_BUS_ADDRESS=disabled: pnpm vitest run src/synthetic-bench.test.ts
```

## Results

### The owner's store (totals)

| What | Value |
|---|---|
| Rows indexed, 10 title columns | 560,250 (285,307 mail subjects, 206,843 attachment names, 39,384 people, 18,662 events, 6,762 meetings, 1,607 files, 1,526 documents, the rest under 200) |
| Build time, all 10 | 1.46 s (mail subjects 1.15 s, attachments 0.19 s) |
| Size after `optimize` | 35.4 MB (mail subjects 30.0 MB, attachments 4.5 MB) |
| Trigram lookup, all 10 kinds, 5 pieces | p50 0.22–0.71 ms, p95 0.26–1.51 ms |
| Plain `instr(lower(title), ?)` scan, same pieces | p50 109–131 ms, p95 118–241 ms |
| One Cyrillic piece | 254 hits by trigram, 193 by scan |
| 1,000 new mail subjects into the subject index, one transaction | 5.8 ms |

### Synthetic store, before and after

Hits are summed over the 15 queries of a set (each command shows at most 20 or 50 a page). "Zero" counts the queries
that found nothing.

| Command | Queries | Before p50 / p95 ms | Before hits (zero) | After p50 / p95 ms | After hits (zero) |
|---|---|---|---|---|---|
| `search notes` | 3-letter starts | 10.54 / 14.1 | 201 (1) | 11.17 / 22.34 | 201 (1) |
| `search notes` | pieces inside words | 11.75 / 18.53 | 180 (1) | 6.82 / 18.45 | 180 (1) |
| `search notes --exact` | 3-letter starts | 11.36 / 14.95 | 199 (1) | 4.19 / 10.75 | 0 (15) |
| `search notes --exact` | pieces inside words | 11.11 / 18.1 | 180 (1) | 4.9 / 15.46 | 0 (15) |
| `documents list` | 3-letter starts | 1.67 / 3.28 | 53 (13) | 8.22 / 21.38 | 441 (1) |
| `documents list` | pieces inside words | 1.83 / 2.6 | 0 (15) | 4.19 / 18.75 | 390 (1) |
| `search events` | 3-letter starts | 1.72 / 9.97 | 24 (13) | 3.67 / 10.65 | 199 (0) |
| `search events` | pieces inside words | 1.92 / 2.63 | 0 (15) | 2.49 / 8.92 | 174 (2) |

The raw numbers: [`synthetic-before.json`](synthetic-before.json), [`synthetic-after.json`](synthetic-after.json).

## What it showed

- **A scan is too slow for typing.** About 110–130 ms per piece over all titles, most of it in mail subjects, against
  under 2 ms with the index. A scan also misses capitalised Cyrillic titles, because SQLite's `lower()` folds Latin
  letters only. The trigram tokenizer folds Cyrillic case itself; ё and е are asked both ways at query time.
- **The index is cheap.** 35 MB and 1.5 s once, on a 5.3 GB store; about 6 ms of extra work per 1,000 synced mails.
- **`documents list` and `search events` now find pieces.** Before, 13 of 15 word starts and all 15 pieces found
  nothing there. They cost a few milliseconds more, because they now read and show the hits.
- **`search notes` finds the same notes.** The old tier ran a second word search over every title; the new lane
  reads the trigram index and touches the notes store only for titles that hold the piece. Its times moved within the
  noise of a shared machine.
- **`search notes --exact` now finds no pieces, on purpose.** `--exact` asks for words as written, so a word's start
  or a piece inside a title is not a match there; a title holding every word whole still comes first. Before, the
  old tier matched any substring under `--exact` too. Typing as you go should use the planned quick mode instead.

## What was not measured

- Cold-cache timing of the on-disk index, and `'rebuild'` itself inside the real migration (the copy step here
  reads the same rows).
- The mail subject lane in `search messages`: the index exists, but the lane is not wired yet.
- Meetings, deals and business lanes of `search all`, and Bun.
- The four modes and two store states of the planned `search all` p95 bench (`search-all-quick`), which was not
  published when this ran.
