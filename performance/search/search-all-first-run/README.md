# Search all: why the first search takes 10 seconds

Measured 2026-11-29 for [cli-core#3476](https://github.com/WireCatLabs/cli-core/pull/3476).

## Why we ran it

On 2026-11-29 the owner's first `wcat search all "<query>" --limit 10 --compact` took about 10.7 s, and a repeat about
3.7 s. `tg personal search conversations` took 4.6 s and 2.1 s. That was wcat 2.0.0 on cli-core 3.2.0, with a 5 GB
store. The question: where do the 10 seconds go, which part is the OS file cache, and which part can we fix? The
answer decided what went into cli-core#3476.

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, Kingston NVMe, Linux 7.0, Node 24.19.0 (`node:sqlite`, SQLite 3.53.3).
  Three agent benchmark trials ran on the same machine at the same time, so warm times vary by about ±0.4 s.
- Data: the owner's store, 5.3 GB, one SQLite file. Totals only: accounts of 18 providers, 77,206 e5-small vectors in
  the `vec0` index, 82,000 words in the meeting index, 21,274 email attachments.
- Installed tool: wcat 2.0.0 (cli-core 3.2.0, cli-base 2.1.0), on the real store, `search all` runs only. Search all
  writes nothing to the store: on the copy it wrote only to the `-shm` lock file.
- Dev builds: cli-core `main` at `99309e18` (before) and the branch of #3476 (after), both bundled the same way, under
  wirecat `main` at `40f6e9b0`. They ran only on a copy of the store in a private tmpfs folder, with a throwaway HOME
  and `DBUS_SESSION_BUS_ADDRESS=disabled:`.
- Query: one common word, `--limit 10 --compact`. Output went to `/dev/null`.

Commands:

```sh
# Cold against warm, installed wcat, real store (evicts the chosen files from the OS cache, read only):
python3 cold.py 2 warm,db,models,code,all -- wcat search all ok --limit 10 --compact
python3 cold.py 1 db,warm -- wcat search all ok --limit 10 --compact --only mail
# Before against after, alternating, on the copy:
python3 ab.py 16 <before>/dist/bin/wcat-wirecat.js <after>/dist/bin/wcat-wirecat.js
# What one run reads from the store:
strace -f -qq -e trace=pread64,openat -o run.txt node <entry> search all ok --limit 10 --compact
python3 reads.py run.txt
python3 pages.py <copy of wirecat.db> run.txt 15
```

Scripts: [cold.py](cold.py), [ab.py](ab.py), [reads.py](reads.py), [pages.py](pages.py). For the per-statement times
and for `pages.py`, `dist/store/drivers/node-sqlite.js` of the dev build was edited for the run only. Each
`get`/`all`/`run` was timed with `performance.now()` and wrote `Q <sql>` to stderr. The per-lane times came from a
timer around each resource in `dist/services/search-all.js`. Both edits were undone before the before/after runs.

## Results

### Cold against warm (installed wcat 2.0.0, real store)

| what was pushed out of the OS cache first | run 1 | run 2 | store MB read back |
| --- | --- | --- | --- |
| nothing (warm) | 3.41 s | 3.50 s | 0 |
| the store file | 7.25 s | 7.08 s | 430 |
| text model, ONNX runtime, engines (150 MB) | 3.35 s | 3.98 s | 0 |
| installed packages and Node | 3.51 s | 3.44 s | 0 |
| all of the above | 7.51 s | 7.37 s | 430 |

The first search of the session, after the machine had been busy for hours, took 11.13 s; the next two took 2.15 s
and 2.17 s.

One resource at a time (`--only`), store pushed out of the cache (cold), then warm:

| `--only` | cold | warm | store MB read |
| --- | --- | --- | --- |
| messages | 2.62 s | 1.87 s | 73 |
| mail | 3.55 s | 1.80 s | 224 |
| notes | 2.21 s | 1.39 s | 136 |
| events | 2.19 s | 1.61 s | 47 |
| crm | 1.94 s | 0.61 s | 85 |
| business | 0.71 s | 0.57 s | 24 |
| meetings | 1.61 s | 1.10 s | 42 |
| tracker | 0.54 s | 0.45 s | 24 |
| all, `--exact` (no meaning search) | 3.20 s | 1.02 s | 225 |

The `wcat` launcher starts a second Node process (`--wcat-dispatch`): `wcat` took 2.71 ± 0.41 s, and the same
command run straight on `wcat-wirecat.js` took 2.52 ± 0.05 s (hyperfine, 4 runs each).

### Where a warm search goes (dev build, copy of the store)

One run, milliseconds since the process started; the second run was within 30 ms of it.

| stage | ms |
| --- | --- |
| Node start, imports, building the program | 550 |
| messages (includes loading the model: tokenizer 316, ONNX session 115) | 830 |
| mail | 300 |
| notes | 120 |
| events | 115 |
| crm | 26 |
| business | 1 |
| meetings | 370 |
| merging, tasks, closing | 10 |
| **total** | **2,370** |

SQL took 987 ms of it, in 2,829 statements. The biggest:

| statement | calls | ms | rows |
| --- | --- | --- | --- |
| meeting word list (`meeting_words_vocab`), for garbled spellings | 3 | 374 | 245,481 |
| message words and stems (FTS5) | 3 | 136 | 239 |
| event vectors, read in pages (spills a 42 MB temp file) | 3 | 98 | 10,559 |
| `vec0` nearest neighbours, one per kind and account | 27 | 79 | 3,909 |
| email attachments not cut into pieces yet | 9 | 71 | 0 |

### What a cold cache pays: store pages one search reads first (dev build, before)

| statement | MB first read | MB read in all | mostly in |
| --- | --- | --- | --- |
| `vec0` nearest neighbours | 140 | 148 | `vector_index_1_vector_chunks00` |
| email attachments not cut into pieces yet | 53 | 480 | `attachments` |
| CRM deals, all of them, matched in memory | 41 | 52 | `deals` |
| notes lane listing documents | 31 | 36 | `documents` |
| attachment names not folded yet, at every open | 17 | 17 | `attachments` |
| message words and stems | 15 | 93 | `embeddings` index, `attachments` index |
| event vectors | 9 | 19 | `calendar_entries` |
| meeting word list | 9 | 27 | `meeting_words_data` |
| everything | **377** | **1,105** | |

### Before and after cli-core#3476 (copy of the store, warm, builds alternating)

| | before | after |
| --- | --- | --- |
| median of 16 runs | 2.20 s (2.00–2.74) | 1.98 s (1.80–2.43) |
| store read, total | 1,105 MB | 742 MB |
| store read, distinct pages | 377 MB | 338 MB |
| result lists, 4 queries, limit 20 | | identical (hash of the refs) |

## What it showed

- **A first search is slow mostly because of the OS file cache, not because of startup.** With only the store pushed
  out, a search took 7.1–7.3 s instead of 3.4–3.5 s and read 430 MB of the store back. The model, the runtime and
  the installed code cost nothing measurable cold on this NVMe disk. At this rate a cold MB costs about 9 ms.
- **Most of those 430 MB are needed by the search as built.** Meaning search scans every e5 vector of each kind
  and account in the `vec0` index: 140 MB, a third of the cold reads. Words-only (`--exact`) read 225 MB and took
  3.2 s cold, 1.0 s warm.
- **Two pieces of maintenance work were repeated for nothing.** The mail index drain runs before every mail query, 9
  times per search. Each time it read the text of every email attachment to find ones without pieces, and found
  none: 53 MB first read, 480 MB in all. The meeting search read the whole meeting word list once per meeting
  account: 374 ms for 3 identical reads. cli-core#3476 picks the attachments from the indexes first and keeps the
  word list while the store does not change. Warm: 2.20 → 1.98 s. Cold: 39 MB fewer to read, about 0.35 s by the
  rate above (an estimate).
- **The rest of a warm search is fixed cost per process:** about 0.55 s to start Node and import the code, about
  0.45 s to load the tokenizer and the ONNX model, and 0.2 s for the launcher's second Node process.
- The gap between the owner's 10.7 s and the 7.1–7.5 s here is not explained. A hypothesis: more of the machine was
  out of the cache that time than the files evicted here.

## What was not measured

- A dev build on a cold cache. A tmpfs copy cannot be pushed out of the cache, and the dev build never ran on the
  real store. The cold gain of #3476 is the drop in distinct pages read, converted at the measured rate.
- `tg search conversations` on the same machine at the same time. Its 4.6 s / 2.1 s are the owner's numbers.
- Fixes for the remaining cold reads: the CRM lane reads every deal (41 MB) to match titles in memory, the notes lane
  lists every document (31 MB), and every open scans attachments for names not folded yet (17 MB; a partial index
  would need a store migration). The event vectors spill to a temp file.
- Reusing the model across searches (a server or a cached query vector), and starting the model load in parallel with
  the word lanes. `node:sqlite` runs on the main thread, so lanes in parallel would not be faster.
- Other queries and limits. A query with no hits and a long question were not timed.
