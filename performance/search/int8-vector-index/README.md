# The int8 vector index in cli-core, through its own store code

cli-core store version 95 (cli-core PR "perf(store): int8 vector index rescored by the full vectors"). Synthetic
vectors only; no real store was opened.

## Why it was run

The owner's cold `search all` took 20–60 s, mostly reading every float vector of a partition
([search-all-real-store](../search-all-real-store/README.md)). [ann-in-sqlite](../ann-in-sqlite/README.md) measured
the fix on his 438,892 real Telegram message vectors: an `int8[768]` vec0 table quantized with
`vec_quantize_int8(v, 'unit')`, its nearest 100 candidates scored again by the float vectors, kept recall@10 at 1.000
with and without a chat and month filter, cut a cold search from 3.1 to 1.3 s and the index from 1,403 to 390 MB.
The owner approved shipping it. That run measured a stand-in table, not cli-core. These questions are about the code
that ships:

1. Does cli-core's own path (`saveVectors`, the triggers, `searchIndex`, `nearestMessages`) keep the exact answer's
   nearest ten at the depth it uses (200), at every width a supported model gives (384, 768, 1024, 1536, 3072)?
2. How long does the fill of an existing store take, and the drop of the float rows after it?
3. Does an older build (cli-core 3.21.0, store version 94) still work on a migrated store?

They decided the rescore depth (200, from ann-in-sqlite's depth table) and whether the migration may run on the
owners' stores.

## Answer

- **Recall@10 1.000 at every width and every depth from 100 up**, in cli-core's own search, on 100,000 vectors at
  768 dimensions and 20,000 at the other widths. The synthetic sets are easier than real data: even 100 candidates
  found every answer, so they cannot choose the depth. The depth of 200 rests on the real vectors in ann-in-sqlite
  (100: recall@10 1.000, recall@50 0.999; 200: both 1.000; 40 ms more cold).
- **No width clips.** Every stored vector has length one, so no value passes the `unit` scale's ±1. Even vectors in
  random directions (`uniform`, no structure, the worst case for rounding) kept 1.000.
- **The index is 3.8–3.9× smaller** than the float one (82.6 against 314.1 MB at 100,000 × 768).
- **Warm time is the same** as the float index without a filter (96 against 98 ms median at 100,000 × 768). The cold
  gain (2.3× on real data) was not measured here.
- **The fill runs about 45,000 vectors a second** (100,000 in 2.2 s; linear: 20,000 at 1,024 dimensions in 0.46 s), and
  dropping the float rows afterwards took 49 ms with its pages in memory. At 2 s per writable open, a store of
  700,000 vectors would move over in about eight opens (an estimate: the real store's joins and a cold disk were not
  measured).
- **cli-core 3.21.0 works on a migrated store.** It opened it, searched by meaning by scan (5 of 5 queries, 10
  results each), wrote 100 vectors, and its health check passed. The new build then found all 1,600 rows in the
  int8 index, in step, and answered all 5 queries exactly as 3.21.0's scan did ([old-build.json](old-build.json)).

## Setup

- Machine: AMD Ryzen AI 9 HX 370 (24 threads), 59 GB RAM, NVMe, Linux 7.0, Node v24.19.0, sqlite-vec 0.1.9. Shared
  with other agents' builds and tests; compare rows of one run.
- Code: cli-core branch `perf/int8-vector-index`, built (`pnpm build`), through `openStoreContext`, `saveVectors`,
  `fillVectorIndexes` and `nearestMessages`.
- Vectors (`bench.mjs`): `topics`, unit vectors around `count / 50` random centres, each about 0.75 cosine from its
  centre; `uniform`, unit vectors in random directions. All in one partition (one account, one chat): vec0 ranks
  within a partition, so that is the hardest case. 50 queries from the same generator.
- Truth: the exact top 10 by dot product over all vectors, in JavaScript. "By depth" asks the int8 table directly for
  100, 200, 400 and 1,000 candidates and scores them by the full vectors, as `searchIndex` does.
- Float: the same store with a float index made the way a build before 95 made it, searched while its int8 twin
  fills. Warm: the median of 50 queries after one pass. Sizes: `dbstat` pages of each index's tables.
- Fill: the int8 table emptied and filled again from `embeddings` by `fillVectorIndexes`. Drop: the last step of a
  migration, the float rows emptied in a write of their own.
- Old build: `@wirecat/cli-core@3.21.0` from npm in a scratch folder (`old-build.mjs`).

```sh
export CLI_CORE=/path/to/cli-core   # built, at perf/int8-vector-index
node --max-old-space-size=6144 bench.mjs results-topics-100000.json topics 100000 768
node --max-old-space-size=6144 bench.mjs results-uniform-100000.json uniform 100000 768
node --max-old-space-size=6144 bench.mjs results-topics-20000.json topics 20000 384 1024 1536 3072
OLD_CORE=/path/to/node_modules/@wirecat/cli-core node old-build.mjs old-build.json   # 3.21.0 installed there
```

## Results

| Vectors | Width | Recall@10 int8 / float | Recall@10 at depth 100 / 200 / 400 / 1,000 | Warm ms int8 / float | Index MB int8 / float | Fill s | Float drop ms |
|---|---|---|---|---|---|---|---|
| 100,000 topics | 768 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 / 1.000 | 96 / 98 | 82.6 / 314.1 | 2.19 | 49 |
| 100,000 uniform | 768 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 / 1.000 | 93 / 91 | 82.6 / 314.1 | 2.11 | 47 |
| 20,000 topics | 384 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 / 1.000 | 12 / 11 | 9.0 / 32.6 | 0.36 | 12 |
| 20,000 topics | 1,024 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 / 1.000 | 27 / 28 | 22.1 / 85.1 | 0.46 | 26 |
| 20,000 topics | 1,536 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 / 1.000 | 37 / 41 | 32.6 / 127.1 | 0.50 | 23 |
| 20,000 topics | 3,072 | 1.000 / 1.000 | 1.000 / 1.000 / 1.000 / 1.000 | 73 / 80 | 64.1 / 253.0 | 1.74 | 42 |

Raw numbers: [results-topics-100000.json](results-topics-100000.json),
[results-uniform-100000.json](results-uniform-100000.json), [results-topics-20000.json](results-topics-20000.json).

A first round of the fill cleared each batch's rows with `DELETE … WHERE rowid IN (…)`, which vec0 answers by reading
the whole table: 100,000 took 3.4 s. The shipped fill deletes one row at a time (2.2 s).

## What was not measured

- **The owner's real store.** Neither disk had room for a copy of the 10 GB store, and no branch build may open the
  real file. The real-data numbers are ann-in-sqlite's stand-in table, not this code: not its rescore through
  `chunks`, `messages` and `chats`, not `search all` end to end, not a cold cache.
- The fill and the float drop on a store of the owner's size and on a cold disk; the eight opens above are an
  estimate.
- Filters (chat, month) through cli-core; ann-in-sqlite measured them on real data.
- A search that a text posted word for word in hundreds of chats crosses: it asks vec0 once more (800 candidates),
  then keeps what it has.
- macOS and Windows.
