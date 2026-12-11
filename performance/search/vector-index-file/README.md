# A vector index in its own file next to SQLite: usearch hybrid, LanceDB, int8 in SQLite

Measured on the owner's real Telegram message vectors, exported read-only (ids, chat, time and vector; no text).
Totals only here: the questions, per-query rows, chat ids and dates stay private (cli-testing rule 3).

## Why it was run

[ann-in-sqlite](../ann-in-sqlite/README.md) found that a cold search by meaning reads the whole partition today
(1.4 GB, 3 s), that `int8[768]` in sqlite-vec cuts it to 1.3 s with recall@10 1.000 under every filter, and that the
graph indexes (sqlite-vec's DiskANN alpha, usearch HNSW) are 10× faster cold but find only 3.5–19 % of the right
answers for "one chat, last 30 days", because they can only filter after the search. The owner then asked to compare
a **separate vector index file next to SQLite**, exactly three ways:

1. **usearch in a hybrid with SQLite**: a planner counts in SQLite how many rows the filter leaves; at or below a
   threshold N it scores just those rows exactly, above N it asks the usearch HNSW file for more candidates than
   needed and drops those that fail the filter, asking again until enough pass. N found from data.
2. **LanceDB as it ships**: one table, IVF_PQ and IVF_HNSW_SQ indexes, btree indexes on chat and time, its default
   prefilter `.where(...)`.
3. **The baseline**: int8 in SQLite (sqlite-vec 0.1.9), as in #543, depth 100.

For each: recall@10 with no filter, one chat in the last 30 days (selective), the last 30 days of all chats (broad)
and one big group over all time (medium); cold and warm time; memory; size; build time; what adding, deleting and
saving 1,000 vectors costs; what happens when the file is missing or older than the store; for LanceDB also its
dependency weight and whether it calls the network. The answer decides what cli-core's store does next (nothing ships
without the owner).

## Answer

454,842 vectors (the Telegram account's messages, EmbeddingGemma 768 dims), 40 questions. "Cold" is a fresh process
with the index files out of the page cache, its open time included; MB read in brackets. The library's own load is
not in these cells. [A whole fresh process](#a-whole-fresh-process) changes the picture: LanceDB's 241 MB library
costs about 0.3 s more when it too is out of the cache.

| Variant | Recall@10: none / broad / selective / medium | Cold ms: none / broad / selective / medium | Warm ms (same order) | On disk | Build | Add + delete 1,000 | Memory (heap / mapped) | Dependency |
|---|---|---|---|---|---|---|---|---|
| **int8 in SQLite** (sqlite-vec 0.1.9, depth 100) | **1.000 / 1.000 / 1.000 / 1.000** | 1,427 / 1,273 / 1,114 / 1,155 (442–450 MB each) | 396 / 163 / 48 / 108 | 404 MB index | 10 s | 25 + 14 ms | 29 / 52 MB | 0.2 MB |
| **usearch f16 hybrid**, mapped (`view`), N 20,000 | 0.978 / 0.970 / 1.000 / **0.733** | 777 (236) / 1,718 (451) / 403 (76) / 2,800 (732) | 2 / 10 / 8 / 70 | 766 MB file + 374 MB int8 copy | 32 s (8 threads) | ≈0.8 s: load 0.2 + add 0.3 + save 0.25 s; not in place | 62 / up to 766 MB | 27 MB (4.3 MB binary) |
| usearch f16 hybrid, loaded (`load`) | the same | 1,466 / 1,727 / 1,651 / 1,561 (768–774 MB each) | 2 / 7 / 6 / 58 | the same | the same | the same | 811 MB / – | the same |
| usearch i8 hybrid, mapped | 0.958 / 0.970 / 1.000 / 0.713 | 355 (197) / 791 (315) / 339 (76) / 936 (413) | 1 / 6 / 6 / 56 | 417 MB file + 374 MB | 19 s | ≈0.6 s, not in place | 62 / up to 448 MB | the same |
| **LanceDB IVF_PQ**, nprobes 100, refine 100 | **0.993 / 0.995 / 1.000 / 0.990** | **105 (53) / 107 (55) / 61 (37) / 107 (55)** | 36 / 37 / 16 / 36 | 1,432 MB (its own float copy 1,401 + PQ 25 + btree 6) | 19 s (write 3 + index 16) | 20 + 5 ms, then `optimize` 90–100 + 10 ms | 109 / 115 MB | 258 MB minimal, 1.1 GB default |
| LanceDB IVF_PQ, nprobes 100, refine 30 | 0.973 / 0.978 / 1.000 / 0.928 | 55 / 64 / 57 / 62 (34–36 MB) | 15 / 16 / 15 / 16 | the same | the same | the same | 91 / 115 MB | the same |
| LanceDB IVF_PQ, its defaults (no refine) | 0.415 / 0.443 / 0.275 / 0.160 | – | 5 / 7 / 6 / 5 | the same | the same | the same | – | the same |
| LanceDB IVF_HNSW_SQ, ef 300 | 0.948 / 0.953 / 0.968 / 0.938 | 432 / 428 / 447 / 474 (391–393 MB each) | 2 / 10 / 5 / 7 | 1,857 MB (index 450) | 26 s | 16 + 4 ms, then `optimize` 3.3 s¹ | 520 / 115 MB | the same |

Filters: broad = the last 30 days of all chats (150,076 vectors), selective = one chat in the last 30 days (1,714),
medium = the largest group over all time (40,728). Cold rows ran at load 2.5–12.6 on a shared machine. ¹ First
`optimize` after the bulk load, which also compacts the table; the steady-state cost was measured for IVF_PQ only.

1. **LanceDB IVF_PQ, tuned, is the only variant that is both fast cold and right with every filter.** At nprobes 100
   and refine 100 it keeps recall@10 ≥ 0.99 in all four cases and answers a cold search in about 0.1 s reading
   37–55 MB, 11–18× faster than int8 in SQLite (1.1–1.4 s, 442–450 MB). That holds for a process that stays open (an MCP
   server). A fresh `node` that loads everything cold and runs one search took 0.54 s for LanceDB against 1.09 s for
   int8 in SQLite, 2× not 11×: most of LanceDB's time is then its own library. Why it works, inferred: LanceDB's documented default is 8,192 rows per partition, about 56 here, so
   nprobes 100 reads every partition (recall stopped changing from nprobes 50). That is not a graph search but a scan of a 48-byte PQ code per vector (22 MB for the partition,
   against 350 MB of int8), with the filter applied first through the btree indexes, then 5,000 candidates rescored
   from the full vectors. Its defaults are not usable: without `refineFactor` recall@10 is 0.16–0.44, and nprobes 20
   finds 35 % for the selective filter.
2. **The usearch hybrid does not beat int8 in SQLite.** HNSW with the filter applied after the search never reached
   recall@10 0.99, not even unfiltered (0.985 at ef 1,000, 0.978 at ef 256), and for a big group spread over the
   whole history it found 73 %: that chat's messages are rarely near a question in the graph, so the loop pulled up to 20,000
   candidates and still came back short in 7 of 40 questions. Pulling that many reads almost the whole file cold
   (732 MB, 2.8 s). The exact path for small filters is good (one chat, last 30 days: 0.40 s against 1.1 s), but it
   needs its own int8 copy of the vectors by key (+374 MB); from `embeddings` by content hash it is 0.66 s.
3. **usearch cannot be updated in place.** A mapped file refuses `add` ("Can't add to an immutable index"); a change
   means loading the whole file (0.2 s warm, 1.4 s cold), adding, and writing a new file (0.5 s), about 1 s for 1,000
   vectors. `remove` only marks keys: the saved file keeps its size. A full rebuild from the store's vectors took 32 s
   (8 s of it reading 455,000 vectors from SQLite cold); catching up a file 5,000 vectors behind took 1.1 s.
4. **LanceDB keeps up cheaply**: on a compacted table, adding 1,000 vectors took 20 ms and they were found by the next
   search before any reindex (LanceDB scans rows not in the index yet); folding them into the index (`optimize`)
   took 90–100 ms, deleting 1,000 took 5 ms plus 10 ms to clean up. The first `optimize` after the bulk build took
   1.5 s and doubled the folder to 2.9 GB until old versions were cleaned. Every write is a new table version, so a
   store must run `optimize` with a cleanup now and then.
5. **LanceDB made no network call** in a build, 40 queries, adds, a merge-insert, deletes and `optimize` (strace:
   zero `socket` and `connect` calls), and it ran with no network at all (`bwrap --unshare-net`). Its binary does link
   `socket`/`connect`/`getaddrinfo` and carries AWS, Google Cloud, Azure and LanceDB Cloud clients, used for remote
   tables only. `@huggingface/transformers` and onnxruntime (about 700 MB) install as optional dependencies by default
   but are not loaded unless an embedding function asks for them.
6. **The threshold N comes out at about 20,000 rows**, set by time, not recall: scoring int8 copies of the filtered
   rows stays under the int8 scan's 1.1 s cold up to a day of messages (20,780 rows, 0.69 s), but a chat spread over
   the whole history costs more per row (40,728 rows, 2.6 s), because its rows sit on more pages. Above N the HNSW path
   is faster warm but not more right. [The sweep](#finding-n) has the numbers.

**Recommendation.** For the owner's question, "a separate index file next to SQLite": **LanceDB IVF_PQ** with
`refineFactor(100)` and nprobes at least the partition count is the winner, with recall@10 ≥ 0.99 under every filter:
11–18× faster than int8 in SQLite on a cold index in an open process, 2× in a fresh process with nothing cached
(0.54 s against 1.09 s), 3× in a fresh process with the files cached (0.16 s against 0.55 s). Do not build the usearch hybrid: it loses
recall on medium filters, cannot change its file in place, and with a broad or medium filter it is slower cold than
int8 (1.7 s against 1.3 s, 2.8 s against 1.2 s). It is faster only for a small filter (0.40 s against 1.1 s), and
that comes from scoring the filtered rows in SQLite, which an int8 store could do too.
LanceDB's cost is real: a 258 MB native package per platform (no Intel Mac build), a second full copy of the
vectors (1.4 GB here, about 1 GB more than the int8 index it would replace, about the same as today's float `vec0`),
and a second store to keep in step with SQLite. **int8 in SQLite**, which cli-core 3.21.0 now ships ([int8-vector-index](../int8-vector-index/README.md); depth
200 there, 100 here), stays the no-new-dependency option:
1.1–1.4 s cold, recall 1.000. The choice is the owner's: [what LanceDB would take](#what-lancedb-would-take-in-cli-core-not-done).

## Setup

- Machine: AMD Ryzen AI 9 HX 370 (24 threads), 59 GB RAM, NVMe (ext4), Linux 7.0, Node v24.19.0 (`node:sqlite`).
  **Shared**: other agents ran builds and tests; the one-minute load is in every row of the raw results. Heavy steps
  ran one at a time under the machine's heavy-job lock.
- Vectors: the owner's store (EmbeddingGemma 768 dims, index table `vector_index_2`), opened read-only with sqlite-vec
  0.1.9; [export.ts](../ann-in-sqlite/export.ts) copied kind `message` of the Telegram account: 454,842 unit vectors
  with chunk id, chat and time. No text left the store. The export was deleted after the run.
- Queries: 40 new questions in the owner's style (25 Russian, 15 English: looking for a developer or designer, a
  lawyer for a residence permit, a flat, a meetup...), written for this run because #543's set had been deleted,
  embedded with the store's model and query prefix by cli-core 3.20.9
  ([embed-queries.ts](../ann-in-sqlite/embed-queries.ts)). Not published.
- Truth: the exact top 50 by cosine over the exported vectors in JavaScript, per filter. Recall@10: the share of the
  exact top 10 a variant returned in its first 10. Filters, by size only: none (454,842), last 30 days (150,076), one
  chat in the last 30 days (1,714), the largest group over all time (40,728); for N also chats of 500, 4,759 and
  11,819 vectors and the last 6 hours, 1, 3 and 7 days (7,603 / 20,780 / 62,567 / 116,941). The 30 days end at the
  newest exported message.
- Cold and warm as in #543 ([run.py](../ann-in-sqlite/run.py)): before each cold query the variant's files (every file
  of a LanceDB folder) are dropped from the page cache with `posix_fadvise(DONTNEED)`, then a fresh process opens them
  and runs one question; warm runs all 40 twice in one process and times the second pass. Memory is `RssAnon` (heap)
  and `RssFile` (mapped file pages) from `/proc/self/status` at the end of the run, the worst over the 40 cold runs.
- **int8 in SQLite**: #543's `int8-unit` family unchanged ([bench.ts](../ann-in-sqlite/bench.ts)): `vec0` with
  `int8[768]` quantized by `vec_quantize_int8(v, 'unit')`, kind and account partition keys, chat and time metadata,
  depth 100 rescored from the float vectors.
- **usearch hybrid** ([hybrid.ts](hybrid.ts)), usearch 2.26.5: a SQLite file stands in for the store, with `meta`
  (chunk id, chat, time, content hash; indexes on chat+time and on time), `embeddings` keyed by (model, content hash)
  as in the store, with hashes that are random like the real ones, and `vectors8` (an int8 copy by key) for the exact
  path. The HNSW file (M 16, expansion_add 128, cosine; f16 or i8) is built from `embeddings`. A query counts the
  filter's rows; at or below N it scores the int8 copies of just those rows, keeps 100 and rescores them from
  `embeddings`; above N it searches the file for `50 × 2 × all / filtered` candidates (100 without a filter), keeps
  those that still exist in `meta` and pass the filter, asks for 4× more while fewer than 50 pass, up to 20,000, and
  rescores the passing ones from `embeddings`. usearch's JavaScript binding has **no filtered search and no
  `searchStream`** (its README's feature table marks filter predicates "no" for JavaScript, and `usearch.d.ts` has
  only `search`), so the loop asks again with a larger count.
- **LanceDB** ([lance.ts](lance.ts)), @lancedb/lancedb 0.42.1 with apache-arrow 21.2.0: one table (id, chat, account,
  kind, occurred_at, vector), written in batches of 50,000, then `Index.ivfPq` or `Index.hnswSq` with
  `distanceType: "cosine"` and otherwise default settings, and `Index.btree()` on chat and occurred_at. Queries:
  `vectorSearch(q).distanceType("cosine").where(...).limit(50)` (the default prefilter), with `nprobes`, `refineFactor`
  or `ef` as in the table. nprobes and refine were chosen on the same 40 questions: recall stopped changing at
  nprobes 50 and above.
- Upkeep: 1,000 vectors added and deleted; for usearch also the file loaded, changed and saved through a temporary
  file and a rename, and a catch-up of a file built 5,000 vectors short; for LanceDB the same changes, a merge-insert
  of 1,000 rows, `optimize` and its cleanup, measured on a fresh build and again on a compacted table.

Commands (scratch paths shortened; `USEARCH` and `LANCE` name the folder the packages are installed in):

```sh
node ../ann-in-sqlite/export.ts <store>/wirecat.db <sqlite-vec 0.1.9>/vec0.so vector_index_2 message 1 vecs/tg
node ../ann-in-sqlite/embed-queries.ts <@wirecat/cli-core 3.20.9> <models>/text questions.txt vecs/q
node ../ann-in-sqlite/bench.ts truth vecs/tg vecs/q.f32 filters.json truth.json
# baseline
node ../ann-in-sqlite/bench.ts build int8-unit int8.db vecs/tg
python3 -I ../ann-in-sqlite/run.py int8-unit int8.db vecs/q.f32 truth.json filters.json 100 none,month,chatMonth,big cold
# usearch hybrid
node hybrid.ts store store.db vecs/tg
node hybrid.ts build store.db f16.usearch f16 8
python3 -I ../ann-in-sqlite/run.py hybrid store.db,f16.usearch,f16:view:n=20000:exact=i8 vecs/q.f32 truth.json \
  filters.json 256 none,month,chatMonth,big warm,cold
python3 -I ../ann-in-sqlite/run.py hybrid store.db,f16.usearch,f16:view:n=0 ...          # always HNSW (sweep)
python3 -I ../ann-in-sqlite/run.py hybrid store.db,f16.usearch,f16:view:n=Infinity:exact=i8 ...  # always exact
node hybrid.ts upkeep store.db f16.usearch f16 vecs/tg 1000
node hybrid.ts catchup store.db f16.usearch f16 5000
# LanceDB
node lance.ts build lance-ivfpq vecs/tg ivfpq
python3 -I ../ann-in-sqlite/run.py lance lance-ivfpq,ivfpq:refine=100 vecs/q.f32 truth.json filters.json 100 \
  none,month,chatMonth,big warm,cold
node lance.ts upkeep lance-ivfpq vecs/tg 1000
node lance.ts steady lance-ivfpq vecs/tg 1000
python3 -I libcold.py 7 load-lance.cjs node_modules/@lancedb,node_modules/apache-arrow,...
python3 -I ../ann-in-sqlite/summarize.py results/
```

## Results

### Finding N

Cold ms (median of 40, the hybrid's 130 ms open not included) and recall@10 by how many rows the filter leaves.
"Always exact" scores just those rows; "always HNSW" is the f16 file with the filter applied after the search
(ef 256, up to 20,000 candidates). int8 in SQLite reads the whole partition whatever the filter: 1.1–1.4 s cold.

| Filter (rows) | Exact, int8 copy + rescore | Exact, float from `embeddings` | Always HNSW, recall@10 | Always HNSW, cold ms (MB read) | Always HNSW, warm ms |
|---|---|---|---|---|---|
| one chat (500) | 76 | 143 | 0.810 | 2,713 (759) | 78 |
| one chat, last 30 days (1,714) | 265 | 660 | 0.693 | 2,730 (759) | 76 |
| one chat (4,759) | 388 | 1,149 | 0.723 | 2,689 (753) | 94 |
| last 6 hours (7,603) | 294 | 1,062 | 0.975 | 3,363 (764) | 103 |
| one chat (11,819) | 444 | 1,712 | 0.693 | 2,678 (756) | 137 |
| last day (20,780) | 695 | 2,017 | 0.955 | 3,041 (727) | 43 |
| largest group, all time (40,728) | 2,615 | 6,172 | 0.733 | 2,599 (732) | 80 |
| last 3 days (62,567) | 2,006 | 3,154 | 0.935 | 2,134 (601) | 19 |
| last 7 days (116,941) | 3,735 | 4,393 | 0.960 | 1,725 (511) | 11 |
| last 30 days (150,076) | 4,684 | 5,582 | 0.970 | 1,671 (451) | 10 |
| none (454,842) | – | – | 0.978 | 668 (236) | 2 |

Every exact row had recall@10 1.000 except the float path on the largest group (0.995, most likely tied scores of
repeated messages at the cut; not checked). Warm, exact costs about 3 µs a row from the int8 copy and 7.5 µs from
`embeddings` by hash (one chat in the last 30 days: 8 and 15 ms; last 30 days: 0.5 and 1.1 s).

HNSW with no filter, by search width (ef), warm: recall@10 0.948 / 0.978 / 0.985 at ef 64 / 256 / 1,000 (1.6 / 2.5 /
5.0 ms). A filter cannot be made right by asking for more: the 20,000-candidate cap already reads most of the file.

### usearch file upkeep

| | f16 | i8 |
|---|---|---|
| Build (read from SQLite + add with 8 threads + save) | 3.7 + 27.2 + 0.7 s | 2.8 + 15.7 + 0.1 s |
| File | 766 MB | 417 MB |
| Change a mapped file | refused: "Can't add to an immutable index" | the same |
| Load, add 1,000, save (warm) | 0.22 + 0.32 + 0.24 s | 0.16 + 0.27 + 0.16 s |
| Remove 1,000, save | 0.4 ms + 0.46 s; file size unchanged | 0.4 ms + 0.28 s |
| Full rebuild with the file missing | 32 s (8.4 s of it reading vectors cold) | – |
| Catch up 5,000 behind (load, read, add, save) | 1.1 s | – |

### LanceDB upkeep

| | IVF_PQ | IVF_HNSW_SQ |
|---|---|---|
| Write 454,842 rows / vector index / two btree indexes | 3.0 s / 15.6 s / 0.05 s | 2.5 s / 23.7 s / 0.03 s |
| Folder: data / index | 1,401 MB / 25 MB (+ 6 MB btree) | 1,401 MB / 450 MB |
| First change after the build: add 1,000 / `optimize` / merge-insert 1,000 / delete 1,000 / cleanup | 12 ms / 1.6 s / 20 ms / 3 ms / 27 ms; 2.9 GB until cleanup | 16 ms / 3.3 s / 26 ms / 4 ms / 65 ms; 3.7 GB until cleanup |
| Compacted table: add 1,000 / found by search before reindex / `optimize` / delete 1,000 / `optimize` + cleanup | 20 ms / yes / 90–100 ms / 5 ms / 10 ms | not measured |

### A whole fresh process

Each `wcat` command is a new process, so the library's own load counts too. [libcold.py](libcold.py) drops the given
files from the page cache, starts `node` on a small script, and times the whole run; median of 7, then the same run
with the files cached.

| Script | Files dropped | Cold ms | Cached ms | Load |
|---|---|---|---|---|
| `node` only | – | 19 | 20 | 3.5 |
| load sqlite-vec | its folder | 27 | 21 | 3.5 |
| load usearch | its folders | 29 | 21 | 3.5 |
| load LanceDB and Arrow (no search) | their folders | 155 | 74 | 3.6 |
| int8 in SQLite: open, one search, rescore 100 | sqlite-vec and the database | 1,087 | 553 | 9.5 |
| LanceDB IVF_PQ: open, one search (nprobes 100, refine 100) | LanceDB, Arrow and the table | 543 | 164 | 12.4 |
| the same | the table only | 226 | 169 | 11.8 |

The two LanceDB rows differ by about 0.3 s: what reading its 241 MB library costs when a search runs, twice what
loading it alone does. A long-lived process (an MCP server) pays it once.

### Dependency weight and the network

| | usearch 2.26.5 | @lancedb/lancedb 0.42.1 |
|---|---|---|
| `npm install` default | 27 MB, 5 packages | 1.1 GB (optional `@huggingface/transformers` 17 MB, `onnxruntime-node` 548 MB, `onnxruntime-web` 141 MB) |
| `--omit=optional` plus the platform package | – | 258 MB, 10 packages (`lancedb.linux-x64-gnu.node` 241 MB, apache-arrow 8.5 MB) |
| Native binary per platform | 4.3 MB (prebuilt, all platforms in the one package) | 241 MB, one package per platform; 0.42.1 lists no `darwin-x64` (Intel Mac) build |
| Imports `socket`/`connect` | no | yes (`getaddrinfo` too); remote table clients for S3, GCS, Azure, LanceDB Cloud compiled in |
| Calls at run time (strace, local folder) | – | none in build, query, add, merge-insert, delete, `optimize`; works under `bwrap --unshare-net` |

## What LanceDB would take in cli-core (not done)

1. **A Lance folder per vector model** beside `wirecat.db` (for example `vectors/<model>.lance/`), with id (chunk id),
   kind, account, chat, occurred_at and the vector; IVF_PQ cosine and btree indexes on chat and occurred_at. Search
   always with `refineFactor(100)` and nprobes at least the partition count (the docs describe `searchEffort(1)` as
   searching every partition; not measured), never the defaults. It would replace the per-model `vec0` table, not `embeddings`: SQLite keeps the vectors by content hash
   for dedupe and rescoring.
2. **Keeping it in step.** SQLite triggers cannot write to Lance. The store already routes every vector change through
   `vector_index_redo`; the same triggers would append `(seq, chunk_id, op)` to a change log table, and each process
   that opens the store for search would first apply the log after the folder's last applied `seq` (add, delete,
   update by merge-insert), then `optimize` when enough rows are unindexed, with a cleanup of old versions. A watermark
   on chunk id alone would miss vectors embedded later for old chunks. A missing or broken folder is rebuilt from
   `embeddings` (about 25–30 s here: 4–8 s to read the vectors from SQLite warm or cold, as the usearch
   build did, 3 s to write, 16 s to index), searching by the int8/float `vec0` path meanwhile.
3. **Several writers.** wcat, tg, wa and the others open the same store; Lance commits by writing a new version, and
   two processes writing at once were not tested. The change log above keeps one writer at a time if applying it takes
   the store's existing write lock.
4. **Packaging.** A 241 MB native package per platform as an optional dependency of cli-core, installed with
   `--omit=optional` semantics for its own optional deps (no transformers, no onnxruntime from LanceDB); macOS Intel
   has no build in 0.42.1 and would keep the SQLite path. Bun was not tested.
5. **Behind int8, not instead of it**: cli-core 3.21.0's int8 index stays the default and the fallback; LanceDB can
   follow behind a flag once 2–4 are answered, with the same harness rerun on macOS.

## What was not measured

- One partition only (Telegram messages of one account); `search all` end to end on no variant.
- 40 questions written for this run, not the owner's own searches; nprobes and refine were tuned on them (recall
  stopped changing from nprobes 50, so the tuning is unlikely to be fitted to these questions).
- LanceDB under several writing processes; LanceDB after many days of small changes (fragment count, cleanup
  policy); IVF_HNSW_SQ's steady-state upkeep; larger `refineFactor` or a custom partition count.
- usearch with a larger graph (M 32) or ef above 1,000 with a filter; the hybrid's change log (the catch-up used a
  key watermark only).
- macOS, Windows, Bun; other file systems. LanceDB's speed on a spinning disk or a network drive.
- The production rescore join (chunks, messages, chats) on any variant: the stand-ins are rowid and hash lookups.
