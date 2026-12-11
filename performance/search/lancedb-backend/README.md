# cli-core's optional LanceDB vector backend, through its own store code

cli-core pull request "feat(store): LanceDB as an optional vector backend" (`vector_backend: sqlite | lancedb`).
Synthetic vectors only; no real store was opened.

## Why it was run

[vector-index-file](../vector-index-file/README.md) measured a LanceDB index next to SQLite on the owner's 454,842
Telegram vectors: IVF_PQ with `refineFactor(100)` kept recall@10 ≥ 0.99 under every filter at about 0.1 s on a cold
index, against 1.1–1.4 s for the int8 index ([int8-vector-index](../int8-vector-index/README.md)). The owner chose to
add LanceDB to cli-core as an optional backend for every kind search by meaning serves, with the int8 SQLite index as
the default. That run measured a stand-in, not cli-core. These questions are about the code that ships:

1. Does cli-core's own search (`nearestMessages`, its candidate loop and the rescoring by the float vectors) keep the
   exact answer's nearest ten with LanceDB under the four filters: none, broad (last 30 days), selective (one chat in
   the last 30 days) and medium (a big group, all time)?
2. Is it faster than the int8 index, warm and cold in a fresh process?
3. What do the build, the catch-up of new and deleted vectors and the disk cost?

They decided how many candidates cli-core asks LanceDB for, and what the owner and WireCat Desktop are told the
option costs.

## Answer

- **How many candidates to ask for decides everything.** The first version asked LanceDB for the int8 index's 200.
  With `refineFactor(100)` LanceDB then reads 20,000 full vectors (142 MB cold), and it was no faster than int8 cold.
  LanceDB already ranks its candidates by the full vectors, so cli-core now asks for **four times the limit** (40 for
  ten results), growing as before when filters drop too many:

  | Candidates | recall@10, worst filter | warm, no filter | cold search, library cached | cold process, all cold |
  | --- | ---: | ---: | ---: | ---: |
  | 200 (int8's depth) | 1.000 | 106 ms | 0.82 s | 1.41 s |
  | 2 × limit | 0.963 (medium) | 30 ms | 0.19 s | 0.72 s |
  | **4 × limit (shipped)** | **0.993 (broad)** | **45 ms** | **0.26 s** | **0.83 s** |
  | 10 × limit | 1.000 | 66 ms | 0.48 s | 1.06 s |
  | int8 index, for comparison | 1.000 | 169 ms | 0.81 s | 1.01 s |

- **At four times the limit, recall@10 is 0.99 or more under every filter** (none 1.000, broad 0.993, selective
  1.000, medium 0.995 warm; 1.000 in every cold cell, 5 queries each). The synthetic set is easier than real data in
  some ways ([int8-vector-index](../int8-vector-index/README.md)); vector-index-file is the evidence on real vectors.
- **Warm it is 3–4× faster than int8 without a filter or with a broad one** (45 against 169 ms; 44 against 137 ms),
  2× with the big group (44 against 81 ms) and equal for one chat.
- **Cold in a fresh process it is 3× faster with LanceDB's library in the page cache** (0.26 against 0.81 s for the
  search; 41 against 202 MB read) and **1.2× faster with the library read from disk too** (0.73–0.83 against
  0.89–1.01 s for the whole process): its 240 MB library costs about 0.35 s to load cold.
- **The copy builds in 20.5 s** (rows copied in 4.3 s, then B-tree indexes and IVF_PQ training, 25 partitions).
- **Catch-up is cheap: 10,000 new vectors in 0.27 s, their deletion in 0.08 s**; 100 in 0.1 s.
- **This run found a bug, fixed in the same pull request.** The first catch-up derived its rows with one query and
  an id list (`k.id IN (…)`). SQLite then walked every embedding of the model first: 158 s for 5,000 ids among
  200,000 vectors. One id at a time takes 36 ms. The build paged the same way and now pages chunk ids first.
- **Disk:** the store is 1.09 GB (vectors and the int8 index). The Lance copy is 1.27 GB right after the build,
  because replaced files are kept for 10 minutes so a search that opened them can finish, and 634 MB once they are
  cleaned up (the float vectors alone are 614 MB).
- **Install:** the linux-x64 package is 241 MB unpacked (plus 2 MB for `@lancedb/lancedb` and 8 MB for
  `apache-arrow`); the compressed downloads are 85–143 MB depending on the platform. Intel Macs have no build.
- **No network.** `strace -e trace=connect,sendto,sendmsg` over a cold search and a catch-up showed only the local
  name-service socket (`/var/run/nscd/socket`, absent).

## Setup

- AMD Ryzen AI 9 HX 370 (24 threads), 59 GB, Linux 7.0, NVMe; Node 24.19.0; LanceDB 0.42.1 (`@lancedb/lancedb`,
  linux-x64-gnu), apache-arrow 21.2.0; cli-core at the pull request's branch, built. Other agents ran on the machine
  (load average 2–7), so cold times carry about ±10 %.
- One account, 200 chats; chat 0 holds 9 % of the messages (the big group), chat 1 about 1 %; a year of messages, a
  third in the last 30 days. Rows per filter: none 200,000, broad 66,422, selective 702, medium 17,967.
- 200,000 unit vectors of 768 dimensions around 4,000 centres (as texts on one topic sit together), 40 queries from
  the same generator; the exact answer is a full dot-product scan under each filter.
- LanceDB as cli-core sets it: IVF_PQ (cosine, one partition per 8,192 rows), `nprobes` = the partition count,
  `refineFactor(100)`; candidates rescored by the float vectors in SQLite, as the int8 path does.
- Cold: before each search `drop.py` evicts the store, its WAL, the Lance folder and (unless `data-only`) LanceDB's
  library from the page cache, then a new Node process opens the store and searches once. 5 queries per filter and
  backend.
- The other candidate depths were run with a temporary edit of `first` in cli-core's
  `src/store/sqlite/vector-search.ts`, on the same store.

```sh
CLI_CORE=/path/to/cli-core node bench.mjs build <folder> 200000 768 > build.json
CLI_CORE=… node bench.mjs warm <folder> > warm.json
CLI_CORE=… node bench.mjs cold <folder> 5 > cold.json
CLI_CORE=… node bench.mjs cold <folder> 5 data-only > cold-data.json
CLI_CORE=… node bench.mjs catchup <folder> 100 1000 10000 > catchup.json
CLI_CORE=… node bench.mjs settled <folder> > settled.json
```

All outputs, every depth included: [results.json](results.json).

## Results at four times the limit

Warm (median of 40 queries, after one pass to warm up):

| Filter | LanceDB ms | recall@10 | int8 ms | recall@10 |
| --- | ---: | ---: | ---: | ---: |
| none | 45 | 1.000 | 169 | 1.000 |
| broad | 44 | 0.993 | 137 | 1.000 |
| selective | 16 | 1.000 | 17 | 1.000 |
| medium | 44 | 0.995 | 81 | 1.000 |

Cold, fresh process (median of 5; whole process / the search alone / MB read from disk):

| Filter | LanceDB, library cold | LanceDB, library cached | int8 |
| --- | --- | --- | --- |
| none | 0.83 s / 0.58 s / 126 | 0.46 s / 0.26 s / 40 | 1.01 s / 0.81 s / 202 |
| broad | 0.79 s / 0.58 s / 127 | 0.47 s / 0.26 s / 41 | 1.01 s / 0.79 s / 204 |
| selective | 0.73 s / 0.48 s / 107 | 0.37 s / 0.17 s / 21 | 0.89 s / 0.68 s / 204 |
| medium | 0.79 s / 0.58 s / 127 | 0.47 s / 0.26 s / 40 | 0.96 s / 0.74 s / 203 |

Recall@10 was 1.000 in every cold cell. The int8 column is from the first cold run; the second agrees within 7 %.

Catch-up (one process adds vectors, then `catchUp()`; then deletes their chunks and catches up again):

| Added | Journal entries | Catch-up | Delete them | Catch-up of the deletion |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 100 | 97 ms | 251 ms | 12 ms |
| 1,000 | 1,000 | 44 ms | 35 ms | 18 ms |
| 10,000 | 10,000 | 266 ms | 151 ms | 83 ms |

## What it showed

- The backend is correct through cli-core's own code, and its catch-up keeps up with any realistic write rate.
- The candidate depth that suits int8 is wrong for LanceDB: its refine step makes every candidate cost 100 full
  vectors. At four times the limit it reads a fifth of what int8 reads and is 3× faster cold once its library is
  cached; the first search after a reboot pays about 0.35 s to load the library.
- The disk cost is a second copy of the float vectors plus up to the same again for 10 minutes after each compaction.

## Not measured

- **The owner's real store.** Skipped: `/home` had 1.8 GB free and the copy needs about the size of the vectors
  twice over. Whether four times the limit keeps 0.99 on real vectors is open; vector-index-file kept 0.99–1.00 there
  asking for ten.
- A refine factor below 100.
- Other widths than 768, other platforms than linux-x64, and Bun.
- Several processes searching while another compacts: covered by cli-core's tests
  (`src/store/lance/lance-concurrency.test.ts`), not timed.
