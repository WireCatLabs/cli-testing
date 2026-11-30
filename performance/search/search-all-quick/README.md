# Search all while typing: the p95 baseline

Measured 2026-11-29 on cli-core `origin/main` at `3e19f1118` (3.4.1), for the search parity work (cli-core
[#3157](https://github.com/WireCatLabs/cli-core/issues/3157), package P3). Script:
[`bench/search-all-quick/bench.ts`](https://github.com/WireCatLabs/cli-core/blob/2abc4e036c36eced4ccdc1ce3912e0cc564a2cd1/bench/search-all-quick/bench.ts)
in cli-core ([#3494](https://github.com/WireCatLabs/cli-core/pull/3494), merged as `2abc4e036`).

Re-run on 2026-11-30 after package P3 (a quick mode, a search that never writes, and a warm `commands --serve` row):
see [After P3](#after-p3-quick-mode-read-only-search-and-a-warm-process).

## Why we ran it

Desktop's Ctrl+K quick search wants results while the user types: type 3 letters, see results at once. Desktop runs
`wcat search all --limit 20 --no-record --json -- <query>` for each query, one process each time, and plans to add
`--exact` to keep it cheap. The search parity audit of 2026-11-29 found that search also writes to the store (index
fills and queue drains), and that wcat always opens the store writable.

The question: how long does `search all` take today for a 3-letter query, a whole word and a 1–2 letter query, with
and without `--exact`, on a read-only and a writable store, with a warm and a cold OS file cache? The answer is the
baseline. Packages P1 (title substrings), P2 (word starts and short queries) and P4a (typos and stems) re-run it before
their pull requests, and P3 (a quick mode and a search that never writes) is measured against it.

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 24 threads, 59 GB RAM, NVMe disk, Linux 7.0, Node 24.19.0 (`node:sqlite`, SQLite
  3.53.3). Other agents' jobs ran on the same machine at the same time (load varied), so the two full runs differ by up
  to about 30%.
- Code: cli-core `3e19f1118` (3.4.1), built to `dist/`. The bench branch adds only the script; `src/` is unchanged.
- wcat: the published `@wirecat/wirecat` 3.2.0, which pins `@wirecat/cli-core` 3.4.0. It cannot run on cli-core main:
  with cli-core 3.4.1 packed in its place it refuses to start with `contract.unacknowledged-override` ("provider shell
  meetings differs from its reviewed shared contract overrides"). So the wcat layer is one cli-core release behind. The
  difference is #3485 (messenger search saves no server finds) and changelog-only commits.
- Data: a synthetic store the script builds from seed 42 (store data version 1), 175 MB, through cli-core's own store
  API: 100,400 messages in 100 chats (English, Spanish and Russian common words, 16 names and syllable-made rare words),
  20,300 mail threads of one email, 1,000 memo notes, 2,200 documents, 3,100 events, 200 meetings with 6,000
  transcript rows, 1,013 tracker items and 500 deals. Some titles are CamelCase words (`AsicMinerValue`). No real
  account, message or store is used. cli-testing has no shared store for `search all`; each earlier search bench built
  its own, so this one does the same. The store is not in `datasets/` because the script rebuilds it in about 100 s.
- Store states:
  - **read-only:** the store opened with `readOnly: true`, holding 1,000 rows written after the last index upkeep (400
    messages, 300 mail threads, 200 documents, 100 events). 300 of them wait in a queue (`document_index_pending` 200,
    `event_index_pending` 100). Messages and mail get their words from SQL triggers at write time.
  - **writable, 1,000 pending:** a fresh copy of that store for every query, opened writable. The open and the search
    do the upkeep, as today.
  - **writable, drained:** one writable copy after every query has run once on it.
- Cache: **warm** runs the same query again. **Cold** pushes the store file out of the OS file cache before each query
  with `dd if=<store> iflag=nocache count=0`. That is `posix_fadvise(POSIX_FADV_DONTNEED)` and needs no root. `fincore`
  showed 0 bytes of the store cached afterwards. The code, Node and the rest of the system stay cached.
- Layers:
  - **cli-core:** `searchAll` from `dist/`, called the way wcat 3.2.0 calls it (`notes:internal`, every messenger
    account, meeting scopes personal and work, limit 20). Each query opens the store, searches and closes it, as a
    process per keystroke would. Open and search are timed apart.
  - **wcat:** the program as Desktop runs it, one Node process per query, timed from start to exit. A subset of the
    queries (see below), 5 rounds warm, 1 cold.
- Queries, fixed by the seed: 50 three-letter word starts (`start3`, such as `ana`, `inf`, `дог`), 20 three-letter
  pieces from inside words (`infix3`, such as `ine` from Miner), 20 whole words (`word`), 5 one-letter (`len1`) and 10
  two-letter (`len2`). Each ran 20 rounds warm and 1 round cold in cli-core. wcat ran the first 10, 5, 5, 2 and 3.
- Modes: default and `--exact`. No meaning: the state folder is empty, so no model is loaded and no vectors exist (see
  "What was not measured").
- Isolation: a throwaway `HOME` and `XDG_*` folders, `WIRECAT_STATE_DIR` and `MESSAGING_STORE` inside the bench folder,
  `DBUS_SESSION_BUS_ADDRESS=disabled:`. The script refuses a store outside its own folder.

## How to run it

One command, in a cli-core checkout:

```sh
pnpm bench:search-all-quick
```

It builds `dist/`, builds the store on the first run (cached after that), installs wcat 3.2.0 into its folder on the
first run, measures, and prints the tables. It also writes `results.md` and `results.json` (every sample) to
`$SEARCH_BENCH_DIR/results/<time>-<commit>/`. A full run with two modes took 22–27 minutes. With three modes and the
`commands --serve` row (the P3 run) it took about 50 minutes. It needs about 600 MB of disk.

Options go after `--`:

```sh
pnpm bench:search-all-quick -- --wcat none                      # cli-core only, about 15 minutes
pnpm bench:search-all-quick -- --mode 'quick:{"quick":true}:--quick'   # add a mode: name, request fields, wcat flags
pnpm bench:search-all-quick -- --scale 0.02 --reps 1 --no-cold   # a two-minute smoke run on a small store
```

`--wcat <path to wcat-wirecat.js>` runs another wcat build, `--wcat-version` another published one, `--rebuild` makes
the store again, and `SEARCH_BENCH_DIR` moves the bench folder (default `$TMPDIR/search-all-quick`). Compare a branch
with this page by the `cli-core` tables and the same store (`data_version` 1, seed 42, scale 1).

## Results

Raw tables of both runs: [results/baseline-3e19f1118.md](results/baseline-3e19f1118.md) (the run below) and
[results/baseline-3e19f1118-run1.md](results/baseline-3e19f1118-run1.md). In run 1 the wcat rows are labelled with
the cli-core query counts, and the hits-by-kind table is missing; both were fixed before run 2.

Every query filled its page of 20 hits, so the hit count does not separate the cells. What was found is in the
hits-by-kind table further down.

### cli-core, total of open and search, ms p50 / p95

| queries | mode | read-only, warm | read-only, cold | writable, pending, warm | writable, pending, cold | writable, drained, warm | writable, drained, cold |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start3 (50) | default | 53 / 112 | 198 / 1,634 | 285 / 338 | 786 / 937 | 51 / 73 | 203 / 356 |
| infix3 (20) | default | 46 / 76 | 162 / 408 | 278 / 307 | 768 / 961 | 44 / 63 | 167 / 310 |
| word (20) | default | 108 / 176 ¹ | 867 / 941 | 361 / 419 | 1,075 / 1,300 | 156 / 199 | 833 / 984 |
| len1 (5) | default | 67 / 110 | 178 / 213 | 324 / 375 | 826 / 835 | 99 / 149 | 178 / 207 |
| len2 (10) | default | 50 / 80 | 160 / 230 | 326 / 391 | 960 / 1,031 | 77 / 130 | 165 / 208 |
| start3 (50) | `--exact` | 21 / 26 | 96 / 145 | 268 / 359 | 926 / 1,008 | 23 / 31 | 106 / 150 |
| infix3 (20) | `--exact` | 21 / 26 | 94 / 100 | 244 / 258 | 946 / 1,093 | 24 / 30 | 106 / 117 |
| word (20) | `--exact` | 68 / 113 | 849 / 951 | 287 / 310 | 1,212 / 1,292 | 68 / 87 | 760 / 867 |
| len1 (5) | `--exact` | 25 / 71 | 108 / 175 | 249 / 269 | 902 / 985 | 23 / 28 | 105 / 107 |
| len2 (10) | `--exact` | 32 / 86 | 92 / 103 | 250 / 263 | 762 / 1,029 | 24 / 30 | 104 / 145 |

¹ 1 of 400 searches stopped at the 2 s time limit ("add chat: or date: to search less of the store").

Store open against search, all queries together, ms p50 / p95:

| state, cache | open | search |
| --- | --- | --- |
| read-only, warm | 4.1 / 7.2 | 41 / 114 |
| read-only, cold | 14 / 47 | 146 / 984 |
| writable, pending, warm | 78 / 103 | 201 / 292 |
| writable, pending, cold | 479 / 564 | 391 / 716 |
| writable, drained, warm | 4.8 / 7.6 | 40 / 148 |
| writable, drained, cold | 14 / 37 | 152 / 898 |

### wcat 3.2.0, a cold spawn per query as Desktop runs it today, ms p50 / p95 per process

| queries | mode | read-only | writable, pending, warm | writable, pending, cold | writable, drained, warm | writable, drained, cold |
| --- | --- | --- | --- | --- | --- | --- |
| start3 (10) | default | fails: `store.not-writable` | 677 / 911 | 1,195 / 1,389 | 645 / 727 | 2,096 / 2,626 |
| infix3 (5) | default | fails | 667 / 684 | 1,152 / 1,184 | 647 / 707 | 1,838 / 3,529 |
| word (5) | default | fails | 864 / 884 | 1,437 / 1,532 | 880 / 1,058 | 1,244 / 1,443 ² |
| len1 (2) | default | fails | 703 / 788 | 1,158 / 1,288 | 724 / 799 | 784 / 869 |
| len2 (3) | default | fails | 676 / 738 | 1,200 / 1,324 | 701 / 771 | 717 / 797 |
| start3 (10) | `--exact` | fails | 643 / 698 | 1,276 / 3,078 | 607 / 674 | 648 / 749 |
| infix3 (5) | `--exact` | fails | 646 / 803 | 1,435 / 1,531 | 583 / 679 | 712 / 1,526 |
| word (5) | `--exact` | fails | 708 / 763 | 1,519 / 1,723 | 707 / 752 | 1,531 / 2,613 |
| len1 (2) | `--exact` | fails | 618 / 631 | 1,153 / 1,339 | 586 / 739 | 706 / 749 |
| len2 (3) | `--exact` | fails | 683 / 720 | 1,194 / 1,608 | 618 / 709 | 758 / 787 |

² 1 of 5 stopped at the time limit (`query.time-limit`). In run 1 all 5 whole words with `--exact`, cold, did.

wcat with a store file it may not write fails at once with `store.not-writable`: it has no read-only open today.

### What was found: hits by kind (cli-core, read-only, warm, one round of each group, 20 per query)

| queries | mode | hits by kind |
| --- | --- | --- |
| start3 (50) | default | note 409, meeting 367, message 101, mail 91, event 13, issue 12, deal 7 |
| infix3 (20) | default | note 293, message 59, meeting 29, mail 9, event 3, issue 1 |
| word (20) | default | message 61, mail 61, note 57, deal 57, meeting 57, event 45, issue 42 |
| len1 (5) | default | note 50, meeting 50 |
| len2 (10) | default | note 100, meeting 100 |
| start3 (50) | `--exact` | note 998 |
| infix3 (20) | `--exact` | note 394 |
| word (20) | `--exact` | note 128, message 48, mail 48, event 48, deal 48, meeting 48, issue 32 |
| len1 (5) | `--exact` | note 100 |
| len2 (10) | `--exact` | note 200 |

## What it showed

- **In Desktop's path today, process start is most of the time.** A cold spawn of wcat per query takes 0.6–0.9 s
  with a warm file cache, whatever the query. cli-core's part of that is 21–160 ms. So about 0.55 s per keystroke is starting Node and loading wcat, which
  no search change removes. Reaching "results at once" needs a process that stays up (or an MCP or server path), on
  top of the search changes. This is an interpretation: Node start and import were not timed apart here; the
  [first-run measurement](../search-all-first-run/README.md) found about 0.55 s for them.
- **`--exact` is the cheap path inside cli-core:** 21–32 ms p50 and 26–86 ms p95 warm for 1–3 letters, against 46–108
  ms p50 by default. Whole words cost 68 ms with `--exact` and 108–156 ms without.
- **But with `--exact`, 3 letters and 1–2 letters find only notes.** All 998 hits for the 50 word starts were notes,
  through the notes title tier, which matches any piece of a title. Messages, mail, meetings, events and the rest gave
  nothing. Without `--exact`, word starts reach meetings, messages and mail too. This matches the audit's FIND-12 and
  BUG-1, and is what P1, P2 and the quick mode should move.
- **A store written since its last upkeep makes the next search 5 to 10 times slower.** On a fresh copy with 1,000 new
  rows a writable search took 244–361 ms warm, against 23–156 ms after the drain. The open alone took 78 ms warm and 479
  ms cold (most likely filling normalized text and stems for the new messages, which a writable open does for up to 5,000 rows), and the search drains the document and event
  queues. A read-only open skips all of that and costs 4 ms. It searched every kind with no lane skipped, but the 300
  rows still queued are not in its word indexes.
- **Cold cache costs about 0.1 s for short queries and 0.8 s for whole words.** In cli-core, 1–3 letters with
  `--exact` took 92–108 ms p50 cold; whole words 760–870 ms, the slowest cells of the bench. The default mode has cold
  outliers to 1.6 s (3 letters) and, through wcat, to 3.5 s. A whole word sometimes hits the 2 s time limit when cold.
- **A read-only wcat is not possible today:** it fails with `store.not-writable` on a file it cannot write.

## What was not measured

- **Meaning.** No model and no vectors, so the default mode here is words only. The real default with a model adds
  about 0.7 s to open the model and 25 ms to embed the query
  ([search-all-meaning](../search-all-meaning/README.md)). Desktop's typing path should not use meaning anyway.
- **wcat on cli-core main,** because wcat 3.2.0 refuses cli-core 3.4.1 (see Setup). wcat read-only and cold read-only.
- **The quick mode,** which did not exist yet. The [After P3](#after-p3-quick-mode-read-only-search-and-a-warm-process)
  run measures it.
- **The owner's store.** This is synthetic and smaller: 175 MB against 5.3 GB, 20k mail threads against 118k. Scans
  grow with rows, so the real numbers are likely higher (a hypothesis).
- **Cold code.** Only the store file was evicted, not Node, wcat or cli-core.
- Node start apart from the search, people and contacts lanes (wcat has them, cli-core's `search all` does not), a
  query with no hits, and the hit order inside a page.

## After P3: quick mode, read-only search and a warm process

Measured 2026-11-30 on the cli-core branch `feat/search-quick-read-only` at `152dacb19`, rebased on `main` at
`8e5449ebe` (3.5.1 with P4b parts 1 and 2), from cli-core
[#3506](https://github.com/WireCatLabs/cli-core/pull/3506). Raw tables: [results/p3-152dacb19.md](results/p3-152dacb19.md).

### Why we ran it

P3 adds `search all --quick` for Desktop's Ctrl+K, makes every search read-only, and moves index upkeep out of search.
The questions:

- Does quick mode reach the target? The target is a p95 well under 100 ms for 3 letters.
- What does a warm `wcat commands --serve` process cost per query, against a cold spawn per query?
- Does quick still find every kind?

The answer decides whether Desktop can switch to `--quick` through `commands --serve`.

### What changed in the setup

- **Modes:** default, `--exact` and `quick` (`--mode 'quick:{"quick":true}:--quick'`).
- **cli-core:** `152dacb19`. Its main differs from the baseline by P1 (title pieces), P2 (word starts), P4a and P4b
  (typos and one query syntax), and P3 itself.
- **wcat:** wcat 3.3.0 with the P3 changes, run against this cli-core checkout. It opens the store read-only, so the
  read-only column now has numbers.
- **The store is rebuilt.** A search no longer drains the index queues, so the bench now indexes its base store with
  the store's upkeep. It keeps the same 1,000 later rows queued: 400 messages, 300 mail threads, 200 documents and 100
  events. 300 of them sit in queues (200 documents, 100 events), as in the baseline. "Writable, drained" is now drained
  by upkeep, not by a search.
- **A new layer, `wcat commands --serve`:** one wcat process started once. Each query is one request line,
  `{"id":n,"argv":["search","all","--limit","20","--no-record","--json",…flags,"--",query]}`. The first round is
  dropped. The process ran after `wcat store migrate`, so it searched the indexed, writable store with a warm file
  cache. This is the path Desktop's quick search uses.
- The machine was shared with other agents' jobs, as before.

### cli-core, 3 letters, ms p50 / p95

| queries | mode | read-only, warm | writable, drained, warm | read-only, cold | baseline read-only, warm |
| --- | --- | --- | --- | --- | --- |
| start3 (50) | default | 102 / 154 | 95 / 141 | 1,106 / 4,103 ¹ | 53 / 112 |
| start3 (50) | `--exact` | 19 / 39 | 21 / 42 | 96 / 1,214 | 21 / 26 |
| start3 (50) | quick | 69 / 111 | 62 / 85 | 969 / 1,602 | — |
| infix3 (20) | quick | 35 / 93 | 29 / 64 | 288 / 1,307 | — |
| word (20) | quick | 59 / 94 | 59 / 86 | 830 / 1,549 | — |
| len1 (5) | quick | 120 / 195 | 93 / 161 | 1,418 / 1,475 | — |
| len2 (10) | quick | 72 / 147 | 60 / 113 | 1,113 / 1,454 | — |

¹ 32 of 50 searches stopped at the 2 s time limit.

### wcat, ms p50 / p95 per query, warm file cache

| queries | mode | a cold spawn per query, read-only | a cold spawn per query, drained | `commands --serve`, drained |
| --- | --- | --- | --- | --- |
| start3 (10) | default | 517 / 612 | 531 / 652 | 109 / 137 |
| start3 (10) | `--exact` | 416 / 466 | 411 / 548 | 33 / 41 |
| start3 (10) | quick | 481 / 562 | 432 / 506 | 78 / 105 |
| infix3 (5) | quick | 445 / 464 | 387 / 447 | 43 / 91 |
| word (5) | quick | 468 / 578 | 435 / 590 | 76 / 121 |
| len1 (2) | quick | 508 / 631 | 456 / 502 | 112 / 157 |
| len2 (3) | quick | 497 / 511 | 430 / 465 | 71 / 130 |

### What it showed

- **The target is missed, narrowly.** Quick mode for 3 letters took 62–78 ms p50 and 85–111 ms p95 warm: 85 ms on a
  drained store in cli-core, 105 ms through `commands --serve`, and 111 ms read-only.
- **A warm process removes most of the cost.** With `commands --serve`, quick 3 letters took 78 ms p50, against 432–481
  ms for a cold spawn per query. That is about 0.4 s saved per keystroke.
- **Quick finds every kind, `--exact` does not.** For the 50 word starts, quick found mail 153, notes 153, events 150,
  deals 148, meetings 145, messages 141, issues 103 and people 7. With `--exact` it was deals 547 and people 7 only.
  Since P1, an exact title matches whole words only, so notes dropped out of `--exact` for word starts.
- **Quick costs about 3.5 times `--exact`, and two thirds of the default:** 69 ms p50 read-only, against 19 ms and
  102 ms. `--exact` is cheap because it finds so little.
- **A read-only wcat works now.** Before, a store file wcat could not write failed with `store.not-writable`.
- **A cold file cache is much slower than in the baseline.** Default 3 letters went from 198 to 1,106 ms p50 cold, and
  32 of 50 searches hit the time limit. Quick took 969 ms p50 cold. One query per lane, quick, cold, showed where the
  time goes:
  - notes about 0.5 s, events 0.3 s, meetings 0.25 s, tracker 0.2 s;
  - messages and mail alone often hit the 2 s limit;
  - people took up to 11 s for two of five queries (`ana`, `mar`), and 2–50 ms warm.

  This is an interpretation: the per-lane run is a probe of 5 queries, not part of the bench. The new lanes that
  match pieces inside titles and names (P1, and the mail subject lane of P3), and typo lookups (P4) read more of the
  store. Which change costs what cold was not measured apart.
- **Upkeep at close is quick.** One writable close indexed 4,300 queued notes, documents and events in 0.9 s, inside
  its 1 s budget.

### What was not measured

- **Main without P3,** so the cold slowdown is not split between P1, P2, P4 and P3.
- `commands --serve` with a cold file cache, or read-only. A process that stays up keeps its own pages warm.
- Meaning, the owner's store, cold code and a query with no hits, as in the baseline.

