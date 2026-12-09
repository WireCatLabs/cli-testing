# Bit vector index with rescore: recall, speed and size

Public benchmark stores and synthetic data only. No real message, store or account was opened.

## Why it was run

A store keeps every text vector twice: once in `embeddings` (768 floats, 3 KB) and once in the sqlite-vec index
that search by meaning ranks by. A storage review proposed keeping the index as one sign bit per dimension
(`bit[768]`, 96 bytes) and scoring its nearest candidates again by the full vectors in `embeddings`. That would save
about 40 % of the room vectors take. The owner chose to keep 768 dimensions (no Matryoshka truncation).

The question: how many candidates must the bit index hand to the rescore (the rescore depth) so that recall@10
stays at 0.99 or above against the exact answer, and what does that cost in query time? The rule set before the
run: take the smallest of 100, 400 and 1,000 that reaches 0.99. The answer decides whether cli-core ships the bit
index (draft branch `perf/bit-vector-index`, store version 91).

## Answer

1. **No depth of 100, 400 or 1,000 reaches 0.99 on questions.** On 410 synthetic questions embedded as queries,
   recall@10 was 0.82 / 0.95 / 0.987 at 18,738 vectors and 0.75 / 0.91 / 0.96 at 100,000. Reaching 0.99 needs
   2,000 at 18,738 (0.996) and 4,096, vec0's most, at 100,000 (0.995). On the 18,738 real vectors alone the miss
   at 1,000 is narrow (0.987, about 1.5 standard errors under 0.99). The clear misses are at 100,000, where 81 % of
   the vectors are noise copies whose effect on recall is unknown.
2. **At those depths the bit index is slower than the float index it replaces.** Search by meaning end to end
   (`nearestMessages`) at 100,000 vectors: float 112 ms median, bit at depth 2,000 196 ms, with recall 0.985. At
   18,738, bit at depth 1,000 took 54.9 ms against 30.5 ms for the float knn. The time most likely goes to reading
   the full vectors from `embeddings` for the rescore: depth 100 took 14 ms with its rescore. The bit search was not
   timed apart from the rescore, and the shared machine makes the medians go up and down between depths.
3. **Passages as queries are the easy case and mislead.** With 500 stored passages held out as queries, depth 100
   already gave 0.993. A likely reason, not measured: a real search embeds a short question with the query prefix,
   which is farther from every passage, so sign bits separate the candidates worse.
4. **The saving is real: 41 % of vector storage.** At 100,000 vectors: `embeddings` 415 MB, float index 314 MB,
   bit index 15 MB. Vectors and index together go from 729 MB to 430 MB. The bit index is about a 20th of the
   float one, not a 32nd: the `hash` column and vec0's own tables do not shrink.
5. **Older builds stay safe on a version 91 store.** cli-core 3.20.1 opened a store the draft migrated, searched by
   meaning (a scan, since it does not read a bit index), wrote 100 vectors through the bit index's triggers, and
   its store check passed. The draft build then found all 1,600 rows in the bit index and answered 5 of 5 queries
   as the scan did.
6. **16 KB pages gain little.** A 1x benchmark store migrated to version 91: 138.5 MB at 4 KB pages, 135.8 MB at
   16 KB (−2 %); search 5.8 ms vs 5.6 ms median, within noise. Not worth a change for new stores.

**Recommendation: do not ship the bit index as designed.** It saves 41 % of vector storage but needs a depth of
2,000–4,096 for recall@10 ≥ 0.99, and at that depth it is slower than the float index. The draft stays unmerged
until the owner decides.

## Setup

- Machine: AMD Ryzen AI 9 HX 370 (24 threads), 59 GB RAM, NVMe, Linux 7.0, Node v24.19.0, sqlite-vec 0.1.9.
  **The machine was shared**: other agents ran builds and test suites the whole time (load 8–30). Medians are
  stable to roughly ±30 %; compare rows of one run, not across runs.
- Code: cli-core branch `perf/bit-vector-index` (commit `2a5e7050d`), built, through its own store code: the
  version 91 migration, `saveVectors`, the bit index's triggers and `nearestMessages`. The 18,738 run used the
  same code with `RESCORE_DEPTH` 400 instead of 2,000; only its "production, bit index" rows depend on it.
- Each figure comes from one run.
- Vectors: EmbeddingGemma (768 dimensions) vectors from six stores of the memory benchmark, round 2 (five 1x
  stores of different WireCat builds and one 10x pilot store), built from its synthetic corpus. Their texts are
  synthetic, written from scratch for the benchmark. One vector per distinct text: 19,238, of which 500 are held
  out as passage queries and 18,738 are stored. The page-size check ran on one of the 1x stores.
- The 100,000 run adds 81,262 synthetic vectors: copies of stored vectors moved by Gaussian noise as far as a
  stored vector is from its nearest neighbour (median cosine 0.83), so each answer has a denser crowd, as in a
  larger archive. These copies are not real texts.
- Every vector is in one partition (one account, one kind of chunk): the hardest case, since vec0 ranks within a
  partition.
- Queries: the 410 distinct questions of the benchmark's question sets (synthetic), embedded locally as queries
  (`task: search result | query:` prefix), and the 500 held-out passages.
- Truth: the exact top 10 by cosine over every stored vector, in JavaScript. Recall@10: the share of those 10 a
  method returned.
- Methods per query:
  - **float knn**: vec0 float index, k = 100, rescored (the first step of the float path).
  - **bit R**: vec0 bit index (`vec_quantize_binary`), k = R, rescored by the full vectors.
  - **production**: `nearestMessages` end to end, with the bit index (depth 400 at 18,738, 2,000 at 100,000), then
    with the float index of version 90 filled from the same rows.
  - A JavaScript-only variant, sign bits of each vector less the pool's mean, measured for recall at 18,738: it was
    worse on questions (0.91 at 400, 0.968 at 1,000, 0.991 at 2,000).

Commands, from a cli-core checkout at that branch, after `pnpm build`:

```sh
node bench/search-quality/bit-rescore.ts out.json 0 <models dir> questions.json <store.db>...       # 18,738
node --max-old-space-size=6144 bench/search-quality/bit-rescore.ts out.json 100000 <same arguments> # 100,000
export CLI_CORE=/path/to/cli-core      # built, at perf/bit-vector-index
node page-size.mjs <store.db> <copy.db>
node new-make.mjs c.db <store.db>; node old-use.mjs c.db; node new-check.mjs c.db   # old-build check
```

`old-use.mjs` runs in a folder where `@wirecat/cli-core@3.20.1` is installed. The scripts and raw results are in
this folder: [bit-rescore.ts](bit-rescore.ts), [results-18738.json](results-18738.json),
[results-100000.json](results-100000.json), [page-size.mjs](page-size.mjs) with [page-size.json](page-size.json),
and [new-make.mjs](new-make.mjs), [old-use.mjs](old-use.mjs), [new-check.mjs](new-check.mjs) with
[old-build.json](old-build.json).

## Results

Recall@10 and median query time (ms). The 410 questions:

| Method | 18,738 recall | 18,738 ms | 100,000 recall | 100,000 ms |
|---|---|---|---|---|
| float knn, k 100 | 1.000 | 30.5 | 1.000 | 114.5 |
| bit, depth 100 | 0.822 | 4.1 | 0.755 | 14.1 |
| bit, depth 400 | 0.951 | 24.2 | 0.906 | 54.0 |
| bit, depth 1,000 | 0.987 | 54.9 | 0.961 | 205.4 |
| bit, depth 2,000 | 0.996 | 80.6 | 0.985 | 246.4 |
| bit, depth 4,096 | 0.9995 | 70.5 | 0.995 | 243.5 |
| production, float index | 1.000 | 34.0 | 1.000 | 112.4 |
| production, bit index | 0.951 (depth 400) | 15.4 | 0.985 (depth 2,000) | 195.7 |

The 500 held-out passages:

| Method | 18,738 recall | 18,738 ms | 100,000 recall | 100,000 ms |
|---|---|---|---|---|
| float knn, k 100 | 1.000 | 25.9 | 1.000 | 149.6 |
| bit, depth 100 | 0.993 | 5.1 | 0.993 | 14.7 |
| bit, depth 400 | 0.9996 | 13.2 | 0.9998 | 69.5 |
| production, float index | 1.000 | 30.1 | 1.000 | 131.0 |
| production, bit index | 0.9996 (depth 400) | 21.8 | 1.000 (depth 2,000) | 236.9 |

Size at 100,000 vectors (SQLite `dbstat`): `embeddings` 415.0 MB, float index 314.1 MB, bit index 15.1 MB.

## What was not measured

- Real archives. No owner store was opened; the 100,000 set is mostly noise copies.
- Filters. Every query searched one whole partition. A chat or date filter runs inside vec0, so it narrows the
  candidates before ranking; a share of hidden chats or deleted messages drops candidates after ranking and would
  lower recall further at a fixed depth.
- Cold page cache: every number is warm, in one process.
- macOS and Windows: the draft's tests ran on Linux only; its CI never ran.
- Faster rescore (for example vectors read in one ordered pass, or float16 copies kept in the index), which might
  make a deeper rescore cheap enough.
