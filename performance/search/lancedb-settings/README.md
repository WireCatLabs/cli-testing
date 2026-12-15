# How cli-core asks LanceDB: refine, widening, empty partitions, cleanup

cli-core pull request "perf(store): ask LanceDB for fewer full vectors, skip empty partitions, keep one version"
(cli-core #3972). The replay and the grid use synthetic vectors only. The audit of the owner's folder and the runs on
his store after the release are reported as totals and ranges only, in
[On the owner's store](#on-the-owners-store-totals-only).

## Why it was run

The owner switched his store to `vector_backend lancedb` ([lancedb-backend](../lancedb-backend/README.md)) and saw a
7.2 GB LanceDB folder for 1.1 M vectors, and a cold `search all` slower than with the int8 SQLite index: 16-17 s and
2.4-2.5 GB read against 13-15 s and 1.7-1.8 GB. A read-only audit of his folder (2026-12-15; owner's store, totals
only) found four causes in how cli-core used LanceDB, not in LanceDB itself:

| Owner's store, totals | Found |
| --- | --- |
| `refineFactor(100)` over `k = 4 × limit` | 40,000-80,000 full vectors per big query; the 83 queries of one cold `search all` read 859 MB in LanceDB (3.5-3.9 s). Refine 20 kept 0.998 of the exact top 100 among 400 candidates (0.993 in smaller groups) for 383 MB (2.1 s) |
| Widening `k × 4` up to 4,096 with the same refine | 409,600 full vectors, 1.6 GB, 6.3 s for one query on the largest group |
| 83 queries per `search all`, one after another | 45 of them on a kind and account with no rows (memories alone: every account) |
| `optimize()` cleaned versions older than 10 minutes | the versions its own compaction had just replaced stayed: 3.5 of the 7.2 GB |

The questions here, on cli-core's own code: after the fixes, does the search still find the exact answer, how many
queries and bytes does a cold `search all` cost, does the folder keep one version and shrink on its next upkeep, and
how does LanceDB then compare with the int8 index on the same replay? They decide the settings cli-core ships and what
the owner is told about keeping LanceDB.

## Answer

- **A cold `search all` replay reads 35 % less through LanceDB: 788 → 512 MB, 83 → 37 queries, 5.7 → 4.5 s**
  (the same number of results, 3,890; which results was checked in the grid below, not here). The 46 skipped queries
  are the kind and account pairs with no rows.
- **The int8 SQLite index still wins on this store: 351 MB and 3.7 s** for the same replay. To refine, LanceDB fetches
  `min(group, k × 20)` float32 vectors per query: about 108,000 here (332 MB at 3 KB each), at random, since 30 of the
  37 groups are smaller than `k × 20` and are fetched whole. The int8 index reads every row of the asked partitions,
  253,000 × 768 B = 194 MB, in order. On the owner's store one message group holds 530,000 rows, which int8 reads whole
  and LanceDB does not. On his store after the release (cli-core 3.22.6, wcat 3.15.7) a cold `search all` took about
  the same time with either backend (LanceDB 12.4-20.0 s, int8 12.0-18.8 s) and LanceDB read 150-350 MB more
  (1.87-2.15 GB against 1.62-1.92 GB), so int8 stays the default and LanceDB an option
  ([below](#after-the-release-cold-search-all-on-the-owners-store)).
- **Cleanup: the folder keeps one version.** A 253,000-vector folder built by the old code was 1.60 GB with 21
  versions (0.80 GB live); the old code's rebuild over it made 3.20 GB with 42. The new code's next upkeep took it to
  **0.80 GB and 1 version in 0.08 s**; the upkeep after that did nothing (1 ms). A new build keeps 1 version.
- **Refine 20 keeps the exact top 10, and costs some of the top 100 here.** The exact top 10 was always among the
  results with nothing filtered (1.000 in every group; 0.990 once filters widen the search). The exact top 100 of the
  largest group dropped to 0.891 (0.997 with refine 100) and of the 20,000 group to 0.982, on these synthetic vectors,
  where the tail of the top 100 is near ties around one topic. On the owner's real vectors the audit measured 0.998 of
  the exact top 100 among the 400 candidates.
- **Widening: keep refine 20 at every step.** With filters that keep 1 candidate in 10 (the search widens once),
  refine 20 kept 0.933 of the exact top 100 and 0.990 of the top 10 on the largest group, for 40,000 full vectors
  against 150,000 with refine 100. Keeping the compressed pool as wide as the first ask (refine `first × 20 / k`)
  kept 0.655 / 0.890; no refine once widened 0.295 / 0.600. Capping LanceDB at 800 candidates and letting the int8
  index answer past it kept 0.958 but read both (473 against 229 ms warm). cli-core keeps refine 20 and the 4,096
  limit: one query fetches at most 82,000 full vectors (about 250 MB at 768 dimensions) instead of 410,000 (1.6 GB
  read for one query on the owner's store).

## Results

### Cold `search all` replay, fresh process per run

83 vector queries shaped as on the owner's store (7 message accounts, 15 mail kind × account pairs, 8 notes and
documents, 4 events, 5 meetings, 6 business, tracker, people and tasks, and memories over every account and 0); 46 of
them on pairs with no rows. Two rounds, before and after interleaved, 3 queries each; medians.

| Code | Backend | LanceDB queries | Read | Time |
| --- | --- | ---: | ---: | ---: |
| before (origin/main, refine 100) | LanceDB | 83 | 788 MB | 5.70 / 5.67 s |
| after (refine 20, empty pairs skipped) | LanceDB | 37 | 512 MB | 4.49 / 4.44 s |
| before | int8 SQLite | - | 351 MB | 3.72 / 3.75 s |
| after | int8 SQLite | - | 351 MB | 3.72 / 3.74 s |

An earlier round on a quieter machine (5 queries) gave the same bytes at lower times: before 3.23 s LanceDB and 2.04 s
int8. Times move with the machine's disk load; the bytes and query counts did not move between rounds.

### Recall and full vectors per refine policy (warm, 10 queries)

Containment: the share of the exact top `limit` (and top 10) among the results, after the lane's filter. Full
vectors: what LanceDB fetches to refine, `min(group, k × refine)` summed over the asks.

| Group | Filter keeps | Policy | Top limit | Top 10 | Full vectors | Asks |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| message, 110,000 rows, limit 100 | all | refine 100 (before) | 0.997 | 1.000 | 40,000 | 1 |
| | all | **refine 20 (shipped)** | 0.891 | 1.000 | 8,000 | 1 |
| | all | refine 10 | 0.809 | 1.000 | 4,000 | 1 |
| | 1 in 10 | refine 100 (before) | 1.000 | 1.000 | 150,000 | 2 |
| | 1 in 10 | **refine 20 (shipped)** | 0.933 | 0.990 | 40,000 | 2 |
| | 1 in 10 | refine 20, k to 800 then int8 | 0.958 | 1.000 | 24,000 + int8 | 2 |
| | 1 in 10 | refine 20, pool kept | 0.655 | 0.890 | 16,000 | 2 |
| | 1 in 10 | refine 20, none once widened | 0.295 | 0.600 | 9,600 | 2 |
| message, 20,000 rows, limit 100 | all | refine 100 / **20** | 1.000 / 0.982 | 1.000 / 1.000 | 20,000 / 8,000 | 1 |
| | 1 in 10 | refine 100 / **20** | 1.000 / 1.000 | 1.000 / 1.000 | 40,000 / 28,000 | 2 |
| | 1 in 10 | pool kept / none once widened | 0.930 / 0.485 | 0.990 / 0.750 | 16,000 / 9,600 | 2 |
| mail thread, 6,000 rows, limit 200 | all, 1 in 10 | every policy but "none once widened" | ≥ 0.999 | 1.000 | ≤ 12,000 | 1-2 |
| note, 2,000 rows, limit 50 | all, 1 in 10 | every policy but "none once widened" | 1.000 | 1.000 | ≤ 4,000 | 1-2 |

Every row is in [results.json](results.json) (`grid`).

### Folder size and versions

| Step | LanceDB folder | Versions |
| --- | ---: | ---: |
| build by the old code | 1.60 GB | 21 |
| the old code's rebuild over it (another journal) | 3.20 GB | 42 |
| next upkeep by the new code (0.08 s) | 0.80 GB | 1 |
| the upkeep after that (1 ms) | 0.80 GB | 1 |

## On the owner's store (totals only)

Owner's store: a `wirecat.db` of about 9.4 GB and a 768-dimension embeddinggemma LanceDB folder. Only totals and
ranges here; the per-query rows, with the owner's query texts, are in cli-private
`reports/2026-12-15-lancedb-owner-store.md`.

### How he got there

| Step | Cold `search all` | Read |
| --- | ---: | ---: |
| int8, before cli-core #3969 and #3970 (own-messages lane, [search-all-own-lane](../search-all-own-lane/README.md)) | 21-23 s, up to 31 s | 2.8 GB |
| int8, after #3969 and #3970 | 13-15 s | 1.7-1.8 GB |
| LanceDB as shipped in cli-core 3.22.5 | 16-17 s | 2.4-2.5 GB |

Switching to LanceDB (`wcat config set vector_backend lancedb`) first stopped at 30 s after about 68,000 of the 1.13 M
vectors, on the setting command's short timeout; with `--timeout 30m` it built the folder: 7,244,188,353 bytes,
1,127,158 rows, 138 partitions in `state.json` (130 per index segment).

### Before the fix: what the 7.2 GB held (read-only audit, LanceDB 0.42.1)

| Part | Size |
| --- | ---: |
| vector column, live (1,127,158 × 768 × 4 B, plus page headers) | 3.46 GB |
| other columns (id, hash, chat, occurred_at, kind, account) | about 48 MB |
| IVF_PQ index, live (48 B a row) | 63 MB |
| BTREE indexes on the filters, live | 28 MB |
| data kept only by the versions the last compaction replaced | 3.53 GB |
| indexes of those versions | 116 MB |
| total | 7.24 GB |

A clean folder would be about 3.6 GB. With LanceDB the same vectors sit on disk three times: float32 in `wirecat.db`
(3.18 GB, the source of truth), the int8 index beside it (0.98 GB, kept as the fallback) and float32 in LanceDB.

- One cold query on the largest message group (about 530,000 rows) at k = 200, refine 100: 0.68 s, 196 MB, the same
  as the synthetic one-query test promised. `search all` sent 83 such queries.
- At k = 4,096 with refine 100 one query read 1.6 GB in 6.3 s; reading the same group whole and exact read 1.67 GB in
  1.1 s.
- Fewer probes lose answers under the account filter: on a document group of about 2,000 rows recall@10 was 0.88 /
  0.62 / 0.42 at 32 / 16 / 8 partitions (1.00 at all), and the automatic choice found 0.50 of the top 10 in groups
  above 1,000 rows on harder queries (the mean of two stored vectors).
- Refine 20 kept 0.998 of the exact top 100 among the 400 candidates of the largest group and 0.993 of the top 50 in
  the smaller groups (worst group 0.64), for 45 % of the bytes refine 100 reads (383 against 859 MB for Lance's part of
  one `search all`, 2.1 against 3.5-3.9 s cold).

### After the release: cold `search all` on the owner's store

cli-core 3.22.6, wcat 3.15.7 (this pull request's settings), 2026-12-15. 3 queries, each run 2 times cold and once
warm with LanceDB, then the same with int8 SQLite (a config folder without `vector_backend`; the same store). Cold =
`posix_fadvise(DONTNEED)` on `wirecat.db*` and every file of the LanceDB folder before the run; bytes = the largest
`read_bytes` summed over `wcat` and its children in `/proc/<pid>/io`, sampled every 0.2 s. Same laptop as in Setup,
load average 1.4-2.5.

| Backend | Cold (6 runs) | Read cold | Warm (3 runs) |
| --- | ---: | ---: | ---: |
| LanceDB | 12.4-20.0 s | 1.87-2.15 GB | 4.0-5.6 s |
| int8 SQLite | 12.0-18.8 s, one run 31.9 s | 1.62-1.92 GB | 3.6-6.0 s |

- **Time: a tie.** Per query, the mean of the two cold runs differs by 0.4-1 s for LanceDB, within the noise of two
  runs; warm it is slower on one query and faster on two. The 31.9 s int8 run met a load spike; the other run of that
  query took 18.8 s.
- **Bytes: LanceDB reads 150-350 MB more** on every query (about 250 MB on average over the six pairs), and keeps its
  own float32 copy on disk.
- **The vectors are no longer most of the cold time.** A cold `search all` takes 12-20 s and reads 1.6-2.2 GB, while
  its vector parts read well under 1 GB (the int8 index is 0.98 GB whole). By bytes, not timed per part.
- Decision: int8 SQLite stays the default, LanceDB (`vector_backend lancedb`) an option.

```sh
python3 cold-owner.py --store ~/.local/share/WireCat --sqlite-config /path/to/xdg-config-without-lancedb \
  "query one" "query two" "query three"
```

## Setup

- AMD Ryzen AI 9 HX 370 (24 threads), 59 GB, Linux 7.0, NVMe; Node 24.19.0; `@lancedb/lancedb` 0.42.1. Other
  agents used the machine; the second rounds ran under disk pressure (`/proc/pressure/io` some avg10 10-19 %).
- cli-core `origin/main` at f273ec37e (3.22.5) as "before", the pull request's branch as "after", both built.
- 253,000 unit vectors of 768 dimensions around 5,060 random centres, in 37 kind × account groups shaped as above
  (largest 110,000; then 30,000, 20,000, 15,000, 10,000; mail 6,000 / 2,000 / 1,000; the rest 500-2,000). One text in
  20 is shared by ten chunks. 10 queries: half from the generator, half the mean of two.
- The replay sends each partition through cli-core's `searchVectors` (`searchPartitions` for memories); `survivors`
  reads each candidate's vector from `embeddings`, scores it, keeps one per text, as the lanes do.
- Cold: `../lancedb-backend/drop.py` evicts the store, its WAL and the LanceDB folder before each run; bytes from
  `/proc/self/io`, so they include opening the store and the survivors' reads, which both backends share. LanceDB's
  library stays in the page cache. The int8 runs keep LanceDB chosen and detach it (`detachLance`), the path every
  search takes when LanceDB cannot answer; choosing `sqlite` would drop the journal and force a rebuild.
- The grid calls `lanceOf(db).knn` with each policy's refine and widens as `searchVectors` does, but stops once
  `limit` survivors are found, without `roundedEnough`'s extra step for a text shared at the edge, so it may count a
  few asks too few. Past a cap it calls `searchIndex` (int8). The exact answer is a full scan of the group's float32
  vectors after the filter. Full vectors are counted as `min(group, k × refine)`, not measured. In `results.json` the
  shipped policy is named "refine 20, k to 4096"; `bench.mjs` now marks it "(shipped)".

```sh
D=/path/to/datasets/lancedb-settings
CLI_CORE=/path/to/cli-core-main  node bench.mjs build "$D" 1          # 253,000 vectors, old code
CLI_CORE=/path/to/cli-core-main  node bench.mjs cold  "$D" 3 before
CLI_CORE=/path/to/cli-core-pr    node bench.mjs upkeep "$D"           # the folder shrinks
CLI_CORE=/path/to/cli-core-pr    node bench.mjs cold  "$D" 3 after
CLI_CORE=/path/to/cli-core-pr    node bench.mjs grid  "$D"
```

The store took 67 s to write and 15 s to copy into LanceDB; it was deleted after the run.

## Not measured

- On the owner's store: where the rest of the cold `search all` time goes (the vector parts read well under 1 GB of
  the 1.6-2.2 GB); the size of his LanceDB folder after the cleanup fix (about 3.6 GB by the audit, not weighed); recall
  on his vectors after the fix (0.998 is the audit's figure at refine 20 before it); more than 2 cold runs and 3 queries.
- macOS and Windows: every run here is on one Linux laptop.
- Running the remaining queries in parallel: after the skip memories send one query, and the lanes of `search all`
  run one after another above this code.
- How often real lanes widen; the grid forces it with a filter that keeps 1 candidate in 10.
- Another index (IVF_SQ, HNSW), float16 vectors, or a flat search for groups smaller than `k × refine`, which would
  read the same vectors in order instead of at random.
- How often a search in another process meets a version the cleanup just removed. A probe on LanceDB 0.42.1 (a table
  opened on one connection, compacted and cleaned up on another, then queried) showed the query rejected with "Not found", not a crash;
  `searchVectors` catches it and that search reads the int8 index.
