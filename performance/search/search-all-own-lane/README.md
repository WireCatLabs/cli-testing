# Why cold `search all` got slow again after 3.13, and the own-messages lane

Measured on the owner's real store, read-only; totals only here. Queries, hits and names are not published
(cli-testing rule 3).

## Why it was run

After the store was compacted on 2026-12-13, a cold `wcat search all '<words> date>=…' --compact` took 6–7 s
([search-all-cold-reads](../search-all-cold-reads/README.md#compacting-the-store-find-2)). On 2026-12-14 the owner
measured 20–25 s cold and 2.1–2.8 GB read with wcat 3.15.1 and 3.15.2, against 13–21 s and 1.2–1.8 GB with 3.13.2,
on the same store. The question: is it the query, the data (pages scattered again) or the code? And if code, what to
change in cli-core.

## Answer

1. **Mostly code.** wcat 3.13.2 ships cli-core 3.21.3; 3.15.x ship cli-core 3.22.x, which added a lane of the owner's
   own messages to `search all` (cli-core [#3918](https://github.com/WireCatLabs/cli-core/pull/3918)). That lane
   runs `from:me <words>`, and its meaning part first lists every own message. Three of its statements read about
   1 GB cold:
   - the list of own-message keys: led by the account index, SQLite read **every message row** to test `outgoing`:
     **865 MB, 8.6–10.4 s cold** (0.36 s warm);
   - counting those messages' chunks: every chunk of the account, **161 MB, 1.3–1.7 s**;
   - reading their full vectors: 343 MB, 4.8 s, of which 146 MB was again every chunk of the account.
2. **The query adds some.** Without the date, 3.13.2 also reads more (1.3–1.7 GB against 0.92–0.94 GB with it).
3. **The data a little.** The int8 vector table was filled again after the compact (3.15.2 indexes every kind,
   cli-core [#3966](https://github.com/WireCatLabs/cli-core/pull/3966)): 880 MB now in 5,685 pieces. Page order is
   still far better than before the compact (below). 3.13.2 read the same ~930 MB as on 12-12 but took 9.6–10.8 s
   instead of 6–7 s; we did not isolate why (load, the new pieces).
4. **Fixed in cli-core [#3969](https://github.com/WireCatLabs/cli-core/pull/3969)**,
   same rows, same hashes:
   - own-message keys led by chats and the `(chat_id, outgoing, sender)` index, named: **865 MB / 8.6–10.4 s →
     40 MB / 0.32 s cold, 0.36 → 0.01 s warm**;
   - chunk count and vector read by the chunks' unique key (`+account_id`): 161 → 17 MB (1.5 → 0.15 s), 343 → 197 MB
     (4.8 → 3.5 s).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 24 threads, 59 GB RAM, NVMe (ext4), Linux 7.0. Shared: `tg serve` wrote to the store
  meanwhile and other agents ran; one-minute load 1.3–2.6.
- Store: the owner's `wirecat.db`, 9.41 GB (2,297,753 pages of 4 KB, 1 free), WAL mode. Nothing written.
- Builds: wcat 3.13.2 (cli-core 3.21.3), 3.15.1 (3.22.2), 3.15.2 (3.22.3), installed from npm.
- Cold: `posix_fadvise(DONTNEED)` on `wirecat.db*` before each run; bytes are the process tree's `read_bytes`.
- Queries: one two-word question, with and without `date>=2025-12-10` (the 12-12 page's query 1).

```sh
python3 -I cold.py '<words> date>=2025-12-10' 2 3.13.2=<old wcat> 3.15.2=wcat          # end to end
SPY_OUT=s.jsonl NODE_OPTIONS="--import ../search-all-cold-reads/spy.mjs" wcat search all '<words>' --compact
SPY_CAPTURE='^SELECT m.id FROM messages m JOIN chats|count\(\*\) AS n FROM chunks' SPY_OUT=c.jsonl NODE_OPTIONS=… wcat …
python3 -I replay.py keys <c.jsonl.capture> <seq> cold 2                              # old SQL against new
python3 -I replay.py chunks <c.jsonl.capture> <seq> cold 2
sqlite3 -readonly -csv <store> "select pageno, name, pagetype from dbstat where name='<table>'"   # page order
```

## Results

### End to end, cold

| Build | Query | Wall s | Read MB |
|---|---|---|---|
| 3.13.2 | with date | 10.8, 9.6 | 921, 935 |
| 3.15.2 | with date | 17.7, 31.2 | 1,895, 1,921 |
| 3.13.2 | without date | 13.4, 12.7 | 1,712, 1,302 |
| 3.15.2 | without date | 13.8, 23.3 | 1,782, 2,725 |

The owner's own runs without the date: 3.13.2 20.8 s / 1,175 MB and 13.4 s / 1,817 MB; 3.15.1 21.6–25.3 s /
2,222–2,842 MB; 3.15.2 20.8–22.8 s / 2,080–2,719 MB. Warm 3.7 s.

### Per statement, one cold run with date (spy, which adds its own time)

| Statement | 3.13.2 | 3.15.2 |
|---|---|---|
| int8 vector scans | 25 calls, 543 MB | 36 calls, 563 MB |
| Own-message keys (`from:me` plus the date) | — | **847 MB, 11.2 s**, 9,773 rows |
| Chunk count of those keys | — | 7 calls, 155 MB, 1.9 s |
| Their full vectors | — | 7 calls, 82–91 MB |
| Meaning inside the notes filter (full vectors) | 157 MB | gone (int8 since #3966) |
| All statements | 918 MB | 1,930 MB |

### The own lane's statements replayed, old SQL against new

Same parameters as captured, rows and their hash equal in every pair.

| Statement | Shipped | Chats first | Chats first, index named |
|---|---|---|---|
| Keys, `from:me` (17,027 rows), cold | 8.6–10.4 s, 865 MB | 0.33 s, 40 MB | 0.32 s, 40 MB |
| Keys, `from:me` plus date (9,773 rows), cold | 8.6–20.7 s, 855–865 MB | **18.0–31.2 s, 765 MB** | 0.32–0.33 s, 38–40 MB |
| Keys, `from:me`, warm | 0.36 s | | 0.01 s |

With a date SQLite led by the time index and read the rows again, so the index is named.

| Statement (17,027 keys) | Shipped, cold | `+account_id`, cold |
|---|---|---|
| Count of their chunks | 1.3–1.7 s, 161 MB | 0.15 s, 17 MB |
| Their full vectors (13,941 rows) | 4.8 s, 343 MB | 3.4–3.7 s, 197 MB |

### Page order on 2026-12-14 against 2026-12-12 (before the compact)

| Table | MB | In order now (12-12) | Pieces now (12-12) |
|---|---|---|---|
| int8 vector chunks (Gemma) | 880 (584) | 92% (77%) | 5,685 (2,533) |
| `messages` | 911 (826) | 80% (6%) | 4,032 (46,014) |
| `chunks` | 237 (213) | 83% (5%) | 8,864 (36,726) |
| `embeddings` | 3,052 (2,511) | 97% (67%) | 8,224 (83,773) |

## What it showed

- The 3.15 regression is the own-messages lane's first step, not the store: one statement read almost the whole
  `messages` table to list own messages, on every `search all` without `from:`/`to:`.
- An index that leads with the chat and holds `outgoing` already existed (store version 82). Leading by chats and
  naming it reads only those entries.
- Counting and reading a few thousand chunks by key went through the account index, so they read every chunk of the
  account. The unique `(chunkable_type, chunkable_id, position)` key answers them.

## What was not measured, and what is left

- End to end with the fix: it reaches wcat with the next cli-core release (a branch build may not open the owner's
  store). By the statements, a cold `search all` should read about 1 GB less.
- What is left in the own lane: about 200 MB and 3.5 s cold of full vectors to rank 14k own messages exactly, for a
  few slots on the page. Ranking them through the int8 index instead is a design decision, not made here.
- The 3.13.2 slowdown from 6–7 s to 10 s with the same bytes.

## Does `search all` scan where an index would do? (follow-up, same day)

### Why

The owner asked: "why don't we use indexes — there should be no scan". Three questions: which statements of a cold
`search all` scan a table, how the 2 GB read splits into vectors, words and tables, and what the LanceDB vector
backend (cli-core [#3941](https://github.com/WireCatLabs/cli-core/pull/3941), `vector_backend: lancedb`, IVF_PQ)
would give at the owner's vector count, to decide whether to switch.

### Answer

1. **Before #3969 there was one scan that mattered, and it hid behind an index.** The own-message keys statement
   used `messages_by_account`, then read each message row to test `outgoing`: 763 MB of the 1,072 MB the table
   statements read, in a plan without the word `SCAN`. The chunk count beside it (155 MB) did the same through
   `chunks_by_account_id`. Both are fixed in #3969.
2. **Every other table read goes through an index or is small.** Plans of all 258 distinct statements of one cold
   run: the `SCAN` lines are FTS5 and vec0 virtual tables, `json_each`, temporary sets built in the same statement,
   and whole reads of small tables (deals 39.5 MB in 0.02 s, organizations 1.5 MB, tasks, finance records, under
   0.5 MB each). Two more reads are large without a scan: the word counts of `later` (49 MB, 0.5 s, FTS5's vocabulary
   table walks each word's list to count it) and meetings' readiness count (23 MB, 0.5 s, every transcript chunk and
   its vector key). Neither has a missing index.
3. **The vector scan has no index to use.** cli-core ships sqlite-vec v0.1.9 (`vec_version()`), whose `vec0` only
   scans: a table with `indexed by diskann(…)` or `indexed by ivf(…)` is refused ("could not parse vector column").
   DiskANN and IVF exist on sqlite-vec's main branch, IVF behind an experimental build flag, in no release we ship.
4. **LanceDB at the owner's scale (988,000 vectors of 768 dimensions, synthetic):** one cold search in a fresh process
   0.72–0.75 s and 177–181 MB read, against 2.7–3.5 s and 963–981 MB for the int8 index; warm 77–95 ms against
   90–855 ms. Recall@10 against the exact answer: 0.96–1.00 (worst: the big group, 0.96) against 1.00. Its copy is
   6.26 GB right after the build (the store with float vectors and int8 index: 5.37 GB), built in 77 s.

### Where one cold `search all` reads (wcat 3.15.2, query without date, before #3969)

| Stage | Calls | Read MB | s (spy adds time) |
|---|---|---|---|
| Table reads by index (the own-message keys 763 MB and its chunk count 155 MB among them) | 3,356 | 1,072 | 10.5 |
| int8 vector scan (vec0, brute force) | 92 | 614 | 2.5 |
| Full vectors by key (rescoring, the own lane's ranking, readiness counts) | 195 | 268 | 4.8 |
| Words (FTS5) | 97 | 123 | 1.7 |
| All | 3,740 | 2,077 | 19.5 |

After #3969, by the replays above, the table reads drop by about 0.9 GB and the full vectors by about 0.15 GB.

### LanceDB against int8 at 988,000 vectors

cli-core's `nearestMessages` through each backend, on a synthetic store built as
[lancedb-backend](../lancedb-backend/README.md) builds it (same script, 988,000 vectors: about the 987,591 Gemma
vectors of the owner's `vector_indexes`), cli-core at #3969's branch. Cold: store, Lance folder and LanceDB's library
dropped from the page cache, a new process per search, 5 queries per filter; load 5.8–6.1.

| Filter (rows) | LanceDB cold search | int8 cold search | LanceDB warm | int8 warm | Recall@10 LanceDB (int8) |
|---|---|---|---|---|---|
| none (988,000) | 0.73 s, 177 MB | 3.54 s, 964 MB | 90 ms | 855 ms | 1.00 (1.00) |
| last 30 days (328,950) | 0.75 s, 181 MB | 3.51 s, 981 MB | 95 ms | 734 ms | 0.98–1.00 (1.00) |
| one chat, 30 days (3,328) | 0.72 s, 177 MB | 2.73 s, 981 MB | 77 ms | 90 ms | 1.00 (1.00) |
| big group (88,612) | 0.72 s, 178 MB | 3.16 s, 972 MB | 77 ms | 510 ms | 0.96 (1.00) |

A fresh process with everything cold: LanceDB 0.99–1.04 s, int8 3.0–3.8 s. Raw output:
[build](lancedb-1m-build.json), [warm](lancedb-1m-warm.json), [cold](lancedb-1m-cold.json).

```sh
SPY_PLAN_ALL=1 SPY_OUT=s.jsonl NODE_OPTIONS="--import ../search-all-cold-reads/spy.mjs" wcat search all '<words>' --compact
python3 -I stages.py s.jsonl
CLI_CORE=<cli-core, built> node ../lancedb-backend/bench.mjs build <folder> 988000 768   # then warm, cold <folder> 5
```

### What it showed, and what it does not

- No index is missing. The slow table reads were indexes that led the wrong way, and #3969 fixed the two large ones.
- What remains is the vectors: about 0.6 GB of brute-force int8 scan and 0.1–0.3 GB of full vectors per cold search.
  sqlite-vec offers no index for it in the version shipped; LanceDB reads about 5× less and is 4–5× faster per
  cold search at this scale, at 0.96–1.00 recall, 6 GB more disk and a 240 MB library (no build for Intel Macs).
- One `search all` makes about 90 vector searches over several kinds and accounts; this run timed one message search.
  The synthetic vectors are easier than real ones in some ways ([int8-vector-index](../int8-vector-index/README.md)).
- Not measured: `search all` end to end with LanceDB on the owner's store (a switch is the owner's decision; his
  config was not changed), and Lance's settled size after replaced files are cleaned (half the first size at 200,000).
