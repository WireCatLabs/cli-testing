# Search by meaning without reading every vector: ANN and quantized indexes inside SQLite

Measured on the owner's real Telegram message vectors, exported read-only (ids, chat, time and vector; no text).
Totals only here: the questions, per-query rows and chunk ids stay private (cli-testing rule 3).

## Why search by meaning reads every vector today

cli-core keeps one sqlite-vec `vec0` table per embedding model. `vec0` is brute force: a search computes the
distance from the question to every vector it may return and keeps the best. Its partition keys (`kind`, `account`)
only split the vectors into separate piles, so a search over the Telegram account's messages still reads that whole
pile: 438,892 vectors of 768 floats, 1.35 GB. Its metadata columns (`chat`, `occurred_at`) are checked row by row
during that same scan; they do not let it skip the vectors. This run shows it: with a cold file cache a search read
1,438 MB with no filter and 1,447 MB with "one chat, last 30 days" (1,587 matching vectors). When the files are not
in memory (after a reboot, or when other work pushed them out) that is 3 s for the messages alone, and `search all`
does it for several partitions, which is where the 20–60 s came from
([search-all-real-store](../search-all-real-store/README.md)).

## Why it was run

The owner: "no sense scanning 2–3 GB every query". He asked for (1) a small bit or int8 index with the best
candidates scored again by the full vectors, and (2) a graph index (HNSW/DiskANN) to compare. Then he narrowed it: an
index inside SQLite, over the vectors the store already keeps, not a second store. The earlier
[bit-vector-index](../bit-vector-index/README.md) run measured bit + rescore on synthetic data warm only and found it
slower than the float scan; it never measured a cold cache, which is the owner's problem.

The questions: which index cuts the cold search most at recall@10 ≥ 0.99 against the exact answer, with and without a
selective filter (one chat, last 30 days); what it costs to build, to keep on disk, and to insert and delete as new
messages arrive; and does it load in `node:sqlite` the way sqlite-vec 0.1.9 does today. The answer decides what
cli-core changes in the store (a draft only; nothing ships without the owner).

## Answer

One partition: the Telegram account's 438,892 message vectors, 40 questions. "Cold" is a search with none of the
index in the file cache; "chat + month" is one chat in the last 30 days (1,587 vectors).

| Variant | Recall@10, no filter / chat + month | Cold ms (MB read), no filter | Cold ms, chat + month | Warm ms, no filter / chat + month | Index on disk | Build | Insert / delete 1,000 |
|---|---|---|---|---|---|---|---|
| A float (today, 0.1.9), k 100 | 1.000 / 1.000 | 3,133 (1,438) | 2,768 (1,447) | 342 / 125 | 1,403 MB | 53 s | 140 / 179 ms |
| **B int8-unit (0.1.9), depth 100** | **1.000 / 1.000** | **1,344 (426)** | **1,073 (434)** | **337 / 37** | **390 MB** | 8 s | 71 / 24 ms |
| C bit (0.1.9), depth 1,000 | 0.995 / 1.000 | 1,531 (103) | 799 (112) | 525 / 18 | 94 MB | 15 s | 31 / 13 ms |
| C bit (0.1.9), depth 2,000 | 1.000 / 1.000 | 1,712 (112) | 766 (116) | (load) / 39 | 94 MB | 15 s | 31 / 13 ms |
| E rescore int8 (alpha.4), oversample 2 | 0.995 / 1.000 | 1,289 (426) | 799 (426) | 403 / 70 | 2,185 MB¹ | 27 s | 100 / 22 ms |
| E rescore bit (alpha.4), oversample 20 | 0.993 / 1.000 | 1,062 (100) | 549 (99) | 623 / 22 | 1,889 MB¹ | 14 s | 79 / 12 ms |
| E DiskANN binary R 32 (alpha.4), L 1,024 | 0.958 / **0.035** | **191 (12)** | 226 (14) | 9 / 12 | 3,645 MB¹ | 536 s | 8,401 / **271,791 ms** |
| A + month partition | 1.000 / 1.000 | 3,611 (1,745) | 1,071 (550) | 380 / 49 | 1,708 MB | 34 s | 356 / 187 ms |

¹ Includes the index's own copy of every float vector (1,803 MB): these index types keep it in their own table and
cannot use `embeddings`, so the store grows instead of shrinking. A, B and C rescore from the vectors the store keeps
already. Index sizes are SQLite pages (`dbstat`) of the index's tables. Warm times of A, B and C at depth 1,000 come
from [the warm pair](#warm-float-against-int8), run back to back at load 1.3–2.0. "(load)": the first bit warm rows
ran during the out-of-memory event (load 26–80) and are not comparable. Cold rows ran at load 1.3–15.

1. **The int8 index on today's sqlite-vec (B, `int8-unit`) is the clear winner and needs no new library.** Same
   recall as today on these questions (recall@10 1.000 with and without each filter at depth 100; recall@50 0.999), a
   cold search 2.3× faster (3.1 → 1.3 s) reading 3.4× fewer bytes (1,438 → 426 MB), warm no slower, the index 3.6×
   smaller (−1.0 GB on this partition alone), and inserts and deletes cheaper. It keeps vec0's partition keys and
   metadata filters, so `chat`, `since` and `before` keep working inside the scan, and it quantizes with sqlite-vec's
   own SQL function, which the store's triggers can call. It is still a full scan, of 1 byte per dimension instead of 4.
2. **sqlite-vec's ANN (DiskANN) is fast but not usable for us yet.** Cold 0.19 s reading 12 MB, warm 9 ms: the only
   variant that does not read the whole partition. But at the widest search list measured recall@10 is 0.96, and
   alpha.4 cannot filter: it refuses partition keys and metadata columns, and it **silently ignores** `rowid IN (…)`,
   returning rows outside the set (checked directly; open upstream PR #348 adds rowid filters). Filtering after the
   search finds 3.5 % of the right answers for one chat in the last month. It cannot update a vector, it took 9 min
   to build, and **deleting 1,000 messages took 272 s** (alpha.2's notes warn DELETEs are expensive). Its int8
   neighbour quantizer stores 25 KB per vector (about 11 GB for this partition): only a 50,000-vector pilot ran.
3. **sqlite-vec's built-in `rescore` gives nothing B does not**, and costs more: it also refuses partition keys and
   metadata (filters only through `rowid IN`, which needs a second lookup), keeps its own float copy (+1.8 GB), and
   its int8 quantizer is the same coarse `[-1, 1]` mapping, which reached recall@10 0.995, not 1.000, at every
   oversample. Its runtime knobs (`oversample=`) are writes, refused on a read-only connection.
4. **Bit + rescore (the old draft) is better on real data than on the synthetic set** (recall@10 0.995 at depth 1,000,
   1.000 at 2,000) and reads only about 100 MB cold, but the rescore reads 1,000–2,000 vectors at random places, so
   it is not faster cold than int8 (1.5–1.7 s against 1.3 s), and production's rescore joins chunks, messages and
   chats for each candidate, which costs more at depth 1,000+ than here.
5. **A month partition key alone helps only dated searches**: last 30 days cold 3.1 → 1.2 s (1,438 → 550 MB), but an
   undated search reads more (1,745 MB), because early months hold a few hundred vectors each and every partition
   fills whole 1,024-vector chunks (+22 % index size). sqlite-vec's docs warn about this oversharding (keep "100's of
   vectors per unique partition key value"). [int8 with the month key](#int8-with-a-month-partition) combines both.
6. **What share of searches carry a date**: 5 of 15 distinct `search all|messages` commands found in local agent
   transcripts had a date field. Those were agent-run commands, not the owner's own typing; a weak signal only.

**Recommendation**: move the vector index to `int8[dims]` with `vec_quantize_int8(v, 'unit')` on sqlite-vec 0.1.9 and
rescore a fixed 100–200 candidates from `embeddings` (what `nearestMessages` already does). It removes about 70 % of
the bytes a cold search reads and 1 GB of store size on this partition. Do not adopt the 0.1.10 alpha: its ANN cannot
filter and its deletes are too slow for a store that deletes messages; re-check when PR #348 ships in a release.
A cold `search all` reads several partitions and other tables; an estimate, not measured: its two Telegram vector
partitions (1.36 + 0.32 GB in [search-all-real-store](../search-all-real-store/README.md)) would read about 0.5 GB
instead of 1.7 GB.

## Setup

- Machine: AMD Ryzen AI 9 HX 370 (24 threads), 59 GB RAM, NVMe (ext4), Linux 7.0, Node v24.19.0 (`node:sqlite`).
  **Shared**: other agents ran builds and tests; the one-minute load is in every row. At 04:13 the machine ran out of
  memory (another job), the kernel killed one of these builds, and for about 20 minutes after it the load was 30–100:
  the rows marked "(load)" below ran then and their times are not comparable.
- Vectors: the owner's store (10 GB, EmbeddingGemma 768 dims, index table `vector_index_2`), opened read-only (`mode=ro`) with
  the sqlite-vec 0.1.9 it was built with. [export.ts](export.ts) copied the index rows of one partition, kind
  `message` of the Telegram account: 438,892 vectors (unit length, as vec0 keeps them) with their chunk id, chat and
  time. No text left the store. The export was deleted after the run.
- Queries: 40 short questions written for this run in the owner's style (25 Russian, 15 English: looking for a
  designer, who recommended a lawyer, a flat to rent, a meetup...), embedded with the store's model and its query
  prefix by cli-core 3.20.6 ([embed-queries.ts](embed-queries.ts)). Not published.
- Truth: the exact top 50 by cosine over the exported vectors, in JavaScript. Recall@10 / @50: the share of the exact
  top 10 / top 50 a variant returned in its first 10 / 50.
- Filters, chosen from the data: none (438,892 vectors); the last 30 days (139,868); one chat, the 10th largest
  (4,632); that chat in the last 30 days (1,587).
- Each variant is its own database file built by [bench.ts](bench.ts), one at a time, measured, then deleted:
  - **A float**: today's table, `vec0(kind text partition key, account integer partition key, chat integer,
    occurred_at integer, embedding float[768] distance_metric=cosine, +hash text)`, then the float vectors of the
    candidates read by key from a rowid table that stands in for `embeddings` and scored, as `nearestMessages` does.
    Depth (k) 100, the messages lane's `max(100, limit × 4)`.
  - **B int8**: the same table with `int8[768]`, the candidates rescored by the float vectors. Two quantizations:
    `int8-unit` uses sqlite-vec's `vec_quantize_int8(v, 'unit')` in SQL (what a store trigger can do); `int8` scales
    each vector by its own largest value in JavaScript (best resolution, but a trigger cannot do it).
  - **C bit**: `bit[768]` with `vec_quantize_binary`, the same rescore (the old draft's design).
  - **E rescore**: sqlite-vec 0.1.10-alpha.4's `indexed by rescore(quantizer=int8|bit, oversample=N)`; it keeps its
    own float copy and rescores inside vec0. Depth = 50 × oversample.
  - **E DiskANN**: alpha.4's `indexed by diskann(neighbor_quantizer=binary, n_neighbors=32)`; depth is the search list
    L (`search_list_size_search`). The int8 quantizer and R = 64 ran as 50,000-vector pilots.
  - **month**: A (and B `int8-unit`) with the month as a third partition key, the filter adding `month >= ?`.
  - **D usearch** 2.26.5 (HNSW, outside SQLite, f16 and i8, M = 16), index file memory-mapped with `view()`
    ([usearch.ts](usearch.ts)); its JavaScript binding has no filtered search, so a filter keeps what it finds in
    `depth` candidates.
- Cold: before each query the variant's files were dropped from the page cache with `posix_fadvise(DONTNEED)` (no
  root; [run.py](run.py)), then a fresh process opened the database and ran that one query. Bytes read are the
  process's own (`fsRead`). Warm: one process ran all 40 queries twice; the second pass is timed.
- Insert and delete: 1,000 vectors added to the built index in one transaction, then deleted.

Commands (scratch paths shortened):

```sh
node export.ts <store>/wirecat.db <sqlite-vec 0.1.9>/vec0.so vector_index_2 message 1 vecs/tg
node embed-queries.ts <@wirecat/cli-core 3.20.6> <models>/text questions.txt vecs/q
SQLITE_VEC=<vec0.so> node bench.ts truth vecs/tg vecs/q.f32 filters.json truth.json
SQLITE_VEC=<vec0.so> node bench.ts build <family> <family>.db vecs/tg "" [R]
SQLITE_VEC=<vec0.so> python3 -I run.py <family> <family>.db vecs/q.f32 truth.json filters.json <depths> \
  none,month,chat,chatMonth warm,cold
SQLITE_VEC=<vec0.so> node bench.ts upkeep <family> <family>.db vecs/tg 1000
USEARCH=<folder> USEARCH_META=vecs/tg node usearch.ts build <file>.usearch vecs/tg f16
python3 -I summarize.py results/
```

## Results

### Depth: how many candidates each variant needs

Recall@10 / recall@50 against the exact answer, 40 questions, no filter (full set, 438,892 vectors):

| Variant | Depth | Recall@10 | Recall@50 | Cold ms | Cold MB read |
|---|---|---|---|---|---|
| B int8-unit | 100 / 200 / 400 | 1.000 / 1.000 / 1.000 | 0.999 / 1.000 / 1.000 | 1,344 / 1,385 / 1,498 | 426–429 |
| B int8 (scaled per vector) | 100 / 200 / 400 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 1,486 / 1,613 / 1,575 | 426–429 |
| C bit | 400 / 1,000 / 2,000 / 4,096 | 0.973 / 0.995 / 1.000 / 1.000 | 0.934 / 0.981 / 0.993 / 0.997 | 891 / 1,531 / 1,712 / 2,253 | 97–132 |
| E rescore int8 | 100 / 200 / 400 | 0.995 / 0.995 / 0.995 | 0.999 / 1.000 / 1.000 | 1,289 / 1,422 / 1,595 | 426–427 |
| E rescore bit | 400 / 1,000 / 2,000 / 4,000 | 0.970 / 0.993 / 0.995 / 0.995 | 0.934 / 0.980 / 0.992 / 0.996 | 594 / 1,062 / 1,218 / 1,522 | 96–115 |
| E DiskANN binary R 32 (L) | 64 / 128 / 256 / 512 / 1,024 | 0.643 / 0.790 / 0.880 / 0.933 / 0.958 | 0.455 / 0.695 / 0.841 / 0.920 / 0.952 | 18 / 30 / 53 / 100 / 191 | 1–12 |

With every filter (last 30 days, one chat, both) B int8-unit kept recall@10 1.000 at depth 100. DiskANN, filtered
after the search (it cannot filter during it) at L 1,024: last 30 days 0.883, one chat 0.113, one chat in the last
30 days 0.035.

### DiskANN pilots at 50,000 vectors

The first 50,000 exported vectors (older messages, so only the unfiltered rows mean anything):

| Variant | Recall@10 at L 64 / 128 / 256 / 512 | Cold ms at L 512 | Build | Index | Insert / delete 1,000 |
|---|---|---|---|---|---|
| float scan (reference) | 1.000 (k 100) | 196 | — | 160 MB | — |
| DiskANN binary R 32 | 0.853 / 0.965 / 0.978 / 0.990 | 69 | 53 s | 415 MB | 2.9 s / 28.3 s |
| DiskANN binary R 64 | 0.900 / 0.968 / 0.985 / 0.993 | 100 | 63 s | 620 MB | 4.2 s / 31.8 s |
| DiskANN int8 R 32 | 0.933 / 0.953 / 0.958 / 0.960 | 271 | 177 s | 1,464 MB | 8.8 s / 11.2 s |

A larger graph (R 64) barely helps; the int8 neighbour quantizer stops near 0.96 and takes 29 KB per vector. Recall
falls as the partition grows: binary R 32 at L 512 is 0.990 at 50,000 and 0.933 at 438,892.

### usearch (outside SQLite, reference only)

HNSW (M 16, expansion_add 128), index file memory-mapped with `view()`, one thread per search:

| Variant | Recall@10 at ef 64 / 128 / 256 / 1,000 / 4,000 | Warm ms at ef 1,000 | Cold ms at ef 128 (MB read) | File | Build (8 threads) | Insert / delete 1,000 |
|---|---|---|---|---|---|---|
| f16 | 0.865 / 0.925 / 0.948 / 0.978 / 0.988 | 2.5 | 196 (176) | 739 MB | 23 s | 334 ms / 0.4 ms + load 694 ms + save 227 ms |
| i8 | 0.728 / 0.788 / 0.835 / 0.880 / 0.883 | 1.8 | 158 (158) | 402 MB | 15 s | 218 ms / 0.4 ms + load 374 ms + save 153 ms |

The ef sweep changes recall, so the setting holds after `view()`. Filtered after the search (its JavaScript binding
has no filter), one chat in the last 30 days at ef 4,000 found 19 % of the right answers. A viewed index cannot be
changed: adding messages means loading the whole file, adding, and writing it back, a second store to keep in step
with SQLite. Its i8 cosine loses too much on these vectors (0.88).

### int8 with a month partition

`int8-unit` with the month as a third partition key, depth 100 (recall@10 1.000 in every row):

| Filter | Cold ms (MB read), int8 | Cold ms (MB read), int8 + month | Warm ms, int8 / int8 + month |
|---|---|---|---|
| none | 1,344 (426) | 1,525 (506) | 340 / 360 |
| last 30 days | 1,202 (434) | 527 (166) | 149 / 112 |
| one chat, last 30 days | 1,073 (434) | 440 (166) | 38 / 18 |

Index 468 MB against 390 MB (+20 %, the half-empty chunks of sparse months); insert 1,000 in 153 ms. A dated search
reads 2.6× fewer bytes, an undated one 19 % more. Worth it only if most searches carry a date; that share is not known
(see point 6 of the answer).

### Warm float against int8

Built again and run back to back, three rounds, load 1.3–2.0 (median ms of 40 questions; range over the rounds):

| Variant | No filter | One chat, last 30 days |
|---|---|---|
| A float, k 100 | 341–343 | 124–129 |
| B int8-unit, depth 100 | 336–339 | 37 |
| C bit, depth 1,000 | 520–529 | 18 |

int8 is not slower than float warm; with a filter it is 3× faster (it checks the metadata first and computes a
quarter of the bytes for the rows that pass). Bit at depth 1,000 is 1.5× slower warm without a filter, the rescore of
1,000 vectors.

## Other candidates

- **sqlite-vec IVF**: not enabled in the alpha.4 build (the release notes say "experimental, not enabled"); its DDL
  `indexed by ivf(nlist=…, nprobe=…)` does not parse. Skipped.
- **Does the alpha load like 0.1.9?** Yes: `db.loadExtension(…/vec0.so)` in `node:sqlite`, the same npm layout
  (`sqlite-vec-linux-x64` and siblings), no network calls in the binary (it imports only libc and math). It read and
  wrote a table 0.1.9 built, and 0.1.9 read it afterwards (same rows, 1,000 rows added by the alpha).
- **vectorlite** (HNSW from hnswlib as a virtual table): npm has only 0.2.0 from August 2024. It loads in
  `node:sqlite` and filters by `rowid IN` inside the graph search, but its graph lives in memory: the table loads the
  whole index file when it is opened and writes the whole file back when the connection closes. Each `wcat` run is a
  new process, so a cold search would read the full index (about the size of the float vectors) every time. That is a
  second store in all but name. Probed at 5,000 vectors only (3 ms per insert). Its main branch has an unreleased
  SQLite-backed DiskANN.
- **libSQL** (`CREATE INDEX … libsql_vector_idx(…)`, `vector_top_k`): DiskANN inside the database file, with its own
  settings (`max_neighbors`, `compress_neighbors`, `search_l`). Its documented example filters after `vector_top_k`
  with a join, the same post-filter problem as above. Using it means replacing `node:sqlite` with the libSQL driver in
  every package that opens the store: a large change, not measured.
- **LanceDB** and **hnswlib-node / faiss-node**: not measured (time; the latter two are stale since 2023–24).

## What it would take in cli-core (not done)

The old [bit draft](../bit-vector-index/README.md) (cli-core branch `perf/bit-vector-index`, store version 91) is
the template; int8 is the same change with another column type and a smaller depth:

1. **Store migration**: a new index table per model, `embedding int8[dims] distance_metric=cosine`, filled from
   `embeddings` through `vec_quantize_int8(v.vector, 'unit')`, kept in a separate table with a `format` column in
   `vector_indexes`, as the draft did. Older builds open newer stores, and an int8 column would refuse their float
   query; with a separate table they keep searching by scan. The fill runs in batches (`fillVectorIndexes`), and
   searches scan until it is ready. The float table is dropped after the fill.
2. **Triggers**: the per-model redo trigger selects `vec_quantize_int8(v.vector, 'unit')` instead of `v.vector`.
   Nothing else changes: `kind` and `account` stay partition keys, `chat` and `occurred_at` stay metadata.
3. **Search**: `searchIndex` asks vec0 with `vec_quantize_int8(?, 'unit')` and must use a fixed depth (100–200) for a
   quantized index. Today it proves the answer exact by comparing index distances and, when it cannot, multiplies k
   up to 4,096 and then falls back to the full scan; int8 distances cannot prove that, so that loop would end in the
   15 s cold scan. The rescore stays as it is: `nearestMessages` already reads the candidates' float vectors.
4. **Optional, later**: a month partition key on the int8 table for dated searches, if
   [the combination](#int8-with-a-month-partition) is worth the larger table and the oversharding risk.

## What was not measured

- One partition only (Telegram messages of one account); `search all` end to end was not run on any variant.
- 40 questions written for this run, not the owner's own searches. Real queries that need a rarer answer might find
  differences that 40 did not.
- macOS and Windows; other page sizes; the store's own `embeddings` table as the rescore source (a rowid table stood
  in; production's rescore reads by hash and joins messages and chats).
- DiskANN at R 64 or with the int8 quantizer at full size (disk), its insert-time search list, and its behaviour after
  many deletes. Recall of the alpha's DiskANN with a working rowid filter (PR #348, not released).
- usearch filtered search (its JavaScript binding has none); LanceDB; libSQL.
- Public or synthetic data: the [bit-vector-index](../bit-vector-index/README.md) page covers synthetic sets warm;
  this run used only the owner's vectors.
