# What a cold `search all` reads on the owner's store, and why

Measured on the owner's real store, offline and read-only; totals only here. Queries, hits, names and per-query rows
are not published (cli-testing rule 3).

## Why it was run

After the int8 vector index (store version 95, [int8-vector-index](../int8-vector-index/README.md)) was filled on the
owner's store, `wcat search all '<a few words> date>=2025-12-10' --compact` still took 14–21 s cold and 4.4–6.3 s
warm; `--only messages` 6–9 s cold and 1.5–2 s warm. int8 had shrunk only the vector part. The owner asked: are
indexes missing, or what else is read? This page answers it statement by statement and names what changed in cli-core
([#3940](https://github.com/WireCatLabs/cli-core/pull/3940)) and what is left as his decision.

## Answer

1. **No index is missing for the slow part.** A cold search reads about 880 MB. 500 MB is the brute-force vector
   scan, which has no index by design. The rest comes from four statements whose plans read far more than their
   answers need. cli-core [#3940](https://github.com/WireCatLabs/cli-core/pull/3940) fixes them without a migration.
2. **Bytes are not the whole cold cost: page order is.** The cold read runs at 40–120 MB/s, far below the disk.
   SQLite reads one 4 KB page per call. The store's pages are scattered: 2.57 GB of its 10.9 GB are free pages, and
   the int8 vector table, filled two seconds per open between other writes, lies in 2,533 pieces across the whole
   file. The same 353 MB of vectors read **4–7× faster from a compact copy** (0.34–0.48 s against 1.55–2.53 s).
   Compacted, the owner's store went from 10.9 to 8.9 GB and a cold `search all` from 15–17 s to 6–7 s; `store
   compact` now does it ([below](#compacting-the-store-find-2)).
3. **Fixed in #3940, measured per statement with the same inputs and the same rows:**
   - the messages words statement: cold 2.3 s → 0.4–0.5 s, warm 0.6 s → 0.09 s;
   - the note links read once per note found: cold 0.5 s → 0.03 s, warm 0.37 s → 0.01 s;
   - meaning inside a notes filter: warm 1.0 s → 0.3 s; cold 6.9 s → 5.6–6.6 s, because the rest of it is 200 MB of
     vectors read one by one.
   Together about 3 s of a 15–20 s cold search and about 1.5 s of a 4.5 s warm one, by the statement times; the
   end-to-end numbers wait for the release (a branch build may not open the owner's store).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe (ext4), Linux 7.0, Node v24.19.0. **Shared**: other agents ran
  benchmarks; the one-minute load was 3–15 during these runs, so single wall times vary by 2× and more.
- Store: the owner's `wirecat.db`, 10.86 GB, 2,650,272 pages of 4 KB, 627,355 of them free (2.57 GB), WAL mode.
- Build: the installed wcat 3.13.1 (cli-core 3.21.1). Nothing was written to the store. No branch build opened it.
- Cold: the store, its WAL and the model files dropped from the page cache with `posix_fadvise(DONTNEED)`
  ([evict.py](evict.py)). Warm: one unmeasured run first.
- Queries: three lead-search questions of 2–4 words, each with `date>=2025-12-10`.

How:

```sh
python3 -I ../search-all-real-store/measure.py <queries> "" cold,warm 2           # end to end
SPY_OUT=spy.jsonl NODE_OPTIONS="--import $PWD/spy.mjs" wcat search all '<query>' --compact   # per statement
sqlite3 -readonly -csv <store> "select pageno, name, pagetype from dbstat" > pagemap.csv
WIRECAT_SQL_SLOW_MS=0 strace -f -y -e trace=pread64,write -o trace.txt wcat search all '<query>' --compact
python3 -I analyze.py trace.txt <stderr file>                                       # per table
python3 -I locality.py                                                              # page order
python3 -I vecread.py <copy file> 3                                                 # compact copy A/B
SPY_CAPTURE='<regex>' SPY_OUT=cap.jsonl NODE_OPTIONS=… wcat search all '<query>' --compact
node replay.mjs cap.jsonl.capture places2|links|score cold,warm 3                    # old SQL against new
```

[spy.mjs](spy.mjs) wraps `node:sqlite` in the installed CLI and writes each statement's time, rows, bytes read
(`/proc/self/io`) and plan, never its values. [replay.mjs](replay.mjs) runs captured statements read-only, old SQL
against the changed SQL, and hashes the rows.

## Results

### End to end before the change (wcat 3.13.1)

| Run | Cold s | Warm s | Cold read MB |
|---|---|---|---|
| `search all`, 3 queries, 12 cold and 10 warm runs | 14.7–21.4 (median 17.6) | 3.5–6.3 (median 4.4) | 857–905 |
| `--only messages`, 3 queries, 2 runs each | 5.8–21.2 (median 6.9) | 1.5–5.7 (median 1.8) | 544–570 |

The 21 s `--only messages` run was at load 3 right after the strace runs; the others were 6–9 s.

### Where one cold search goes (query 1, wcat 3.13.1, 20 s wall, load 7)

The statements sum to 17.8 s and 879 MB.

| Statement | Calls | Cold s | Read MB | Warm s | What it reads |
|---|---|---|---|---|---|
| Meaning inside the notes of the date filter (`scoreNotes`) | 2 | 5.1 | 152 | 0.62 | full vectors of 23,642 chunks, one by one by hash; a liveness check per chunk |
| int8 vector scans (messages, conversations, mail, people, …) | 25 | 5.1 | 497 | 0.81 | the whole partition; the Telegram messages partition alone 425 MB in 3.6 s |
| Messages words statement (words, stems, attachments, sender and chat) | 2 | 2.4 | 51 | 0.41 | 39 MB of whole message rows to read a sender id |
| Rescoring message candidates by their full vectors | 7 | 1.1 | 29 | 0.02 | 2,067 vectors by hash |
| Rescoring mail candidates | 18 | 1.0 | 31 | 0.02 | 2,984 vectors by hash |
| `later`'s word counts over four vocabularies | 1 | 0.54 | 24 | 0.05 | |
| Links of each note found | 100 | 0.47 | 7 | 0.30 | the whole links table per call |
| Mail words statement | 3 | 0.43 | 12 | 0.06 | |
| Notes matching the date filter | 2 | 0.37 | 39 | 0.02 | every document, the date is computed per row |
| Meeting word list (kept per process) | 1 | 0.34 | 11 | 0.15 | 83,236 words |
| 1,750 other statements | | 1.5 | 26 | | |

### By table (query 1, strace of every read)

1.68 million reads of 4 KB for 186,187 distinct pages (763 MB). SQLite's page cache is 2 MB by default, so a page is
read again from the OS cache when a statement walks back to it.

| Table or index | Distinct MB | Reads |
|---|---|---|
| int8 vector chunks (`vector_index_int8_2_vector_chunks00`) | 414 | 101,005 |
| `embeddings` (full vectors) | 112 | 37,590 |
| `embeddings` key index | 55 | 51,809 |
| `messages` | 50 | 47,572 |
| `documents` | 38 | 1,210,853 |
| `chunks` | 15 | 3,868 |
| `emails` | 13 | 14,463 |
| meeting word index | 11 | 2,683 |
| `attachments` key index | 9 | 44,328 |
| `attachments` | 8 | 3,292 |
| `links` | 6 | 139,898 |
| all others | 32 | |

`documents` was read 1.2 million times for 38 MB: the liveness check of `scoreNotes` read `deleted_at`, which sits
after the body, so every check walked the body's overflow pages again, once per chunk.

### Page order

| Table | MB | Next page in tree order is the next page on disk | Pieces on disk |
|---|---|---|---|
| int8 vector chunks (Gemma) | 584 | 77% | 2,533 (mean 56 pages) |
| int8 vector chunks (e5, small) | 31 | 99% | 80 |
| `embeddings` | 2,511 | 67% | 83,773 |
| `embeddings` key index | 72 | 8% | 15,283 |
| `messages` | 826 | 6% | 46,014 |
| `chunks` | 213 | 5% | 36,726 |

Reading the 449 vector blobs of the Telegram messages partition (353 MB) cold:

| File | Wall s | Disk MB | MB/s |
|---|---|---|---|
| The store | 1.55, 2.45, 2.53 | 422 | 139–228 |
| A compact copy of the same blobs (on `/`, same disk) | 0.37, 0.48, 0.34 | 353 | 729–1,031 |

### The changes in cli-core #3940, statement by statement

Captured from one cold search with their parameters, then run read-only on the store, the old SQL against the new.
Rows: the same count every run; the row hashes matched in pairs within a run but changed between some runs for the old
SQL too (the store was receiving synced messages meanwhile).

| Statement | Change | Cold s (MB) before → after | Warm s before → after |
|---|---|---|---|
| Messages words, 4 statements | sender and chat check through `messages_by_id_scope`, attachments led by the matched row keys | 2.3 (52) → 0.42–0.48 (22) | 0.60–0.63 → 0.09 |
| same, attachments change alone | | 2.2 (52) → 1.5–1.6 (45) | 0.51–0.62 → 0.09–0.12 |
| same, index change alone | | 2.3–2.5 (52) → 1.2–1.3 (29–36) | 0.61–0.72 → 0.53–0.66 |
| Note links, 100 statements | only the sides asked for, so the from/to indexes are used | 0.46–0.64 (7.6) → 0.03 (0.6) | 0.35–0.40 → 0.01 |
| `scoreNotes`, 2 statements | liveness once per note | 6.8–7.0 (202) → 5.6–6.6 (202) | 0.97–1.04 → 0.31–0.35 |

## What it showed

- **No missing index explains the cold time.** The plans used indexes everywhere except the vector scan (brute force
  by design), the notes date filter (the date is computed per document, 0.37 s) and the note links (fixed). Two plans
  picked the wrong index or a full row: fixed.
- **The vector scan is the largest cold cost left (5 s, 500 MB), and half of it is page order.** A filter pushed into
  the scan would not help this query: 93% of the Telegram account's 459,418 message vectors are dated after
  2025-12-10.
- **Meaning inside a notes filter reads every chunk's full vector by hash (200 MB random).** It ranks all notes of
  the filter exactly, and the total of found notes counts them. Reading int8 vectors through the index instead
  (sqlite-vec 0.1.9 accepts `rowid IN (…)` in a KNN query, probed on a synthetic table) would cut it to about 15 MB,
  but changes the ranking from exact to int8 plus rescoring and the total's meaning; not done without a decision.
- **A larger SQLite page cache did not help.** `PRAGMA cache_size = -65536` halved system time (0.85 → 0.40 s warm)
  but not wall time under this load (Q1 warm 4.4–4.7 s against 4.5–6.2 s), so it was not changed.

## Compacting the store (FIND-2)

### Why

FIND-2 above: half of the cold vector scan is page order, and 2.57 GB of the store were free pages. The owner compacted
his store by hand and then decided that every CLI gets `store compact` and that `serve` compacts weekly at night
(cli-core [#3962](https://github.com/WireCatLabs/cli-core/pull/3962)). Two questions: what the compact gave
on the real store, and whether the command in cli-core gives the same on a store made out of order on purpose.

### The owner's store, by hand (2026-12-13, totals only)

`tg personal store backup <new file>` (`VACUUM INTO`, 99 s), `quick_check` of the copy: ok, `tg serve` stopped, no
process holding the file, the copy put in place, serve started again.

| | Before | After |
|---|---|---|
| Store file | 10.9 GB | 8.9 GB |
| Cold `wcat search all '<words> date>=…' --compact` | 15–17 s | 6–7 s |
| Cold `--only messages` | 6–7 s | 2.5–2.8 s |
| Warm | unchanged | unchanged |

### A synthetic store through cli-core's `compactStore`

[compact-synthetic.py](compact-synthetic.py) builds a 1.5 GB SQLite file the way a sync fills one: rounds of 200
messages, then their chunks, then their vectors (768 random bytes, as an int8 vector), and a second model's vectors
beside them; then it deletes a quarter of the chats and drops the second model, as a model change does. It times four
cold reads three times each (store dropped from the page cache with `posix_fadvise(DONTNEED)` after `sync`, checked
with `fincore`), runs [compact.mjs](compact.mjs) (cli-core's `compactStore` from the branch build, the code
`store compact` and serve run), and times them again. Synthetic data only: random bytes and made-up words.

```sh
python3 -I compact-synthetic.py <cli-testing>/datasets/store-compact-synthetic <cli-core checkout, built> 1500
```

Machine: AMD Ryzen AI 9 HX 370, NVMe (ext4), Linux 7.0, Node v24.19.0 (SQLite 3.53.3) for the compact, Python's
SQLite 3.46.1 for the reads, load 3–7 (other agents ran). Raw output: [compact-synthetic.jsonl](compact-synthetic.jsonl).

| | Before | After |
|---|---|---|
| File | 1.57 GB, 14.0% free pages | 1.03 GB (−34%), 0 free |
| Pages in order (next page in tree order is the next on disk): messages / chunks / vectors | 91% / 94% / 96% | 99% / 99% / 99% |
| Cold scan of every vector | 1.69–1.73 s | 0.18–0.30 s |
| Cold scan of every chunk | 1.22–1.23 s | 0.11–0.17 s |
| Cold read of one chat's messages by index | 0.12–0.13 s | 0.11–0.11 s |
| Cold read of 2,000 random messages by id | 0.13–0.14 s | 0.12–0.13 s |
| Compact itself | | 7.6 s |

### What it showed

- **Scans gain the most: 6–9× on the vectors, 7–11× on the chunks.** Before, a scan read pages a quarter empty and
  jumped every ~20 pages, which defeats the disk's read-ahead; after, it reads one run. This is the brute-force vector
  scan of `search all`, the largest cold cost above.
- **Point reads barely move** (2,000 random rows, one chat by index): each is one page whichever order the file has.
- **Free pages undercount what a compact gives back.** The file shrank 34% with only 14% free pages: deleting a quarter
  of the rows left pages partly empty, which `freelist_count` does not see. Serve's weekly rule therefore also counts
  the share of pages added since the last compact (25% or more), and a store never compacted is compacted once from
  256 MB.
- The owner's store, end to end: about 2.5× on a cold `search all` and on `--only messages`, 2 GB back.

## What `store compact` does now

Details in cli-core's [ARCHITECTURE, "Compaction"](https://github.com/WireCatLabs/cli-core/blob/main/docs/dev/ARCHITECTURE.md#compaction):
the write lock held from before the copy until after the swap, a writer elsewhere gets `store.busy`, the path never
stands empty, refused while another process has the store open or when the copy would not fit. `serve` runs it between
2:00 and 5:00, at most weekly, when 20% of pages are free or a quarter were added since; `store_compact: off` stops it.

## What was not measured

- End-to-end `search all` with #3940: it reaches wcat with the next cli-core release.
- `store compact` itself on the owner's store: the 10.9 → 8.9 GB result is from his hand-made copy, the same
  `VACUUM INTO`. The command was measured on the synthetic store only.
- The synthetic store's tables are plain SQLite, not the WireCat schema with its word and vector indexes.
- int8 rescoring for meaning inside a notes filter (a design change, above).
- Other queries' shapes: questions without a field, `--exact`, other lanes alone.
