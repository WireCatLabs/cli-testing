# Where a cold `search all` spends its time, and whether a 1-bit vector prefilter helps

Measured on the owner's real store, read-only; totals only here. Query texts, hits, names and per-query rows are not
published (cli-testing rule 3): they are in cli-private `reports/2026-12-16-cold-search-all-breakdown.md`.

## Why it was run

With wcat 3.15.7 (cli-core 3.22.6, `vector_backend: sqlite`) the owner measured a cold
`wcat search all "<query>" --compact` at 12–19 s and 1.6–1.9 GB read, warm 3.6–6.0 s, on three ordinary questions.
The int8 index ([int8-vector-index](../int8-vector-index/README.md)) was expected to bring that down. The owner's
question: where does the rest go? And aren't the vectors quantized first (int4?), shouldn't that be much faster? The
decision it fed: what to fix in cli-core, and whether a smaller vector code (1 bit per dimension) is worth a migration.

## Answer

1. **Vectors are quantized to int8** (`vec_quantize_int8(v, 'unit')`, 1 byte per dimension, 768 bytes a vector), in
   sqlite-vec 0.1.9 `vec0` tables partitioned by kind and account. There is no int4 and no binary vector index in
   cli-core: the 4-bit file on disk (`model_q4.onnx`) is the model's weights, not vectors. A `bit[768]` index was
   tried before and left unmerged ([bit-vector-index](../bit-vector-index/README.md)). Full float vectors stay in
   `embeddings` (3.2 GB) and rescore the candidates.
2. **The vector part was under a third of a cold search (27–31 %)**: the int8 scan 2.4 s / 630 MB, the rescore by full vectors
   1.7–2.9 s / 77–119 MB. The rest went to statements that read rows they never kept, words search, and JavaScript.
3. **Five statements read 0.56–0.72 GB for nothing.** Fixed in cli-core
   [#3974](https://github.com/WireCatLabs/cli-core/pull/3974): cold 13.7 → 10.1 s, 19.6 → 16.7 s, 17.4 → 11.7 s;
   read 1.74 → 1.02 GB, 1.86 → 1.30 GB, 1.93 → 1.32 GB; same output byte for byte. The released build (wcat
   3.15.8, cli-core 3.22.7) matches the replay: 10.0, 16.2 and 11.6 s cold, 1.02, 1.30 and 1.28 GB read
   ([after the release](#after-the-release-wcat-3158-cli-core-3227)).
4. **A 1-bit prefilter does not clearly win, so it was not built.** On the owner's 530,000 message vectors with 40
   real query vectors, matching today's recall@10 (0.995) needs about 3,200 candidates from the bit codes. The bit
   scan would read 51 MB instead of 407 MB (about 1 s less cold), but rescoring 3,200 candidates cold costs 0.9–1.0 s
   against 0.2 s for today's 400. Net 0.2–0.4 s on a 10–17 s search, for a migration and a backfill.
5. **Query embedding is not the cost**: about 0 ms through the warm embed worker. Without the worker
   (`WIRECAT_EMBED_WORKER=0`) loading the model and embedding takes 0.34 s warm and 0.48 s cold (220–237 MB read).
6. **Round 2: the words lane read rows to drop them, too.** A `from:me` question placed its candidates without the
   scope index and paged every row: 2.4 s / 194 MB to keep 300. Mail that may name a person read each mail's body:
   1.2 s / 101–319 MB. Fixed in cli-core [#3977](https://github.com/WireCatLabs/cli-core/pull/3977) with no
   migration. Released in wcat 3.15.9 (cli-core 3.22.8), side by side with 3.15.8 at the same load: q2 18.5 → 15.7 s
   and 1,305 → 1,165 MB cold, q3 14.4 → 13.3 s and 1,331 → 1,076 MB, q1 level. The output is the same byte for byte
   in the replay. The same PR makes `namedChat` read every account `search all` reads, not wcat's notes alone
   ([round 2](#round-2-the-words-lane-and-the-named-chat-cli-core-3977)).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 24 threads, 59 GB RAM, NVMe (ext4), Linux 7.0, Node 24, SQLite 3.53.3 through
  `node:sqlite`. Shared with other agents; one-minute load 3–6 during the runs.
- Store: the owner's `wirecat.db`, 9.7 GB, page size 4 KB, opened only by wcat itself and by read-only scripts
  (`readOnly: true`, `PRAGMA query_only`). No copy was made.
- Build: wcat 3.15.7 with cli-core 3.22.6 from npm, the embed worker warm, the mMARCO reranker on disk.
- Cold: `posix_fadvise(DONTNEED)` on `wirecat.db*` before each run; bytes are the process tree's `read_bytes`.
- Profile: [hook.mjs](hook.mjs), loaded with `NODE_OPTIONS=--import`, wraps every `node:sqlite` statement and records
  its time, the main thread's `read_bytes` delta, the row count and the call stack (statement shapes only, no values).
  It captures two stacks per statement over about 4,400 statements, so it adds some time to every row; both sides of
  each comparison ran with it.
- "After": the cli-core branch cannot open the real store (cli-core rule), so `PROF_EMULATE=1` makes the hook replay
  the five changes at the SQL level on the installed build: the same statements the branch issues, or for
  `countTotal: false` no statement. Its `search all` output was byte-identical to the unmodified run for all three
  questions.
- Questions: three ordinary ones, by shape only: q1 a two-word "looking for a <role>"; q2 a question about one's own
  promises this week (goes through discovery); q3 a three-word topic.
- Each cold figure is the median of 3 runs, warm of 2, the before and after runs interleaved.

```sh
python3 -I run.py queries.json q1 cold out                     # before; queries.json stays private
python3 -I run.py queries.json q1 cold out PROF_EMULATE=1      # after
python3 -I stages.py out/q1-cold-*.jsonl                        # stage medians
python3 -I analyze.py out/<one>.jsonl                           # slowest statements, timeline, gaps
PROF_FULL=200 ... ; node replay.mjs <out>.full <n> [params] [sql-file]   # replay one statement, edited or not
PROF_QVEC=1 ...                                                 # capture the query vectors of each knn (private)
VEC0=<vec0.so> node --max-old-space-size=8000 recall-owner.mjs <qvec dir> <account>
node --max-old-space-size=8000 synth.mjs 530000 40
node rescore-cost.mjs <account> 3200                            # after dropping the page cache
```

`out/*.full` (statement values) and `*.qvec` (query vectors) hold private data; they stay on the machine.

## Results

### Stages of one cold `search all`, before → after (seconds / MB read)

| Stage | q1 | q2 | q3 |
|---|---|---|---|
| Startup: launcher and program to the first statement | 0.34 | 0.34 | 0.35 |
| People ties of the page (`shownReasons`) | 1.97 / 597 → 0 | 2.45 / 525 → 0 | 2.81 / 328 → 0 |
| Chat named in the question (`namedChat`) | 1.17 / 79 → 0.03 / 2 | not run | 1.68 / 226 → 0.06 / 8 |
| Count of every message hit (`countLucene`) | 0.06 / 0 → 0 | not run | 0.97 / 74 → 0 |
| Meetings: any vectors? (`status`) | 0.52 / 26 → ~0 | 0.37 / 21 → ~0 | 0.34 / 20 → ~0 |
| Later lane (`withLater`) | 0.50 / 43 → 0.31 / 10 | 0.41 / 35 → 0.24 / 9 | 0.45 / 44 → 0.25 / 9 |
| **int8 vector scan** (vec0 knn, every lane) | 2.48 / 630 | 2.46 / 631 | 2.41 / 630 |
| **Rescore by full vectors** | 1.73 / 77 | 2.75 / 112 | 2.55 / 103 |
| Messages by meaning, other statements | 0.94 / 44 | 0.96 / 47 | 0.91 / 43 |
| Messages by words and discovery | 1.81 / 116 | 5.46 / 341 | 2.37 / 331 |
| Mail and documents, notes, meetings, events, people lanes | 0.6 / 71 | 1.0 / 91 | 0.7 / 70 |
| Other statements | 0.15 / 55 | 0.18 / 56 | 0.21 / 56 |
| JavaScript and waits between statements | 1.37 | 3.08 | 1.63 |
| After the last statement (print, exit) | ~0 | ~0 | ~0 |
| **Total before** | **13.7 / 1,737** | **19.6 / 1,861** | **17.4 / 1,926** |
| **Total after** | **10.1 / 1,018** | **16.7 / 1,298** | **11.7 / 1,322** |

Beside the lanes the reranker child process loads mMARCO (about 0.7 s: tokenizer 0.5 s, ONNX session 0.2 s) and
scores the first 50 messages; it is alive 5–8 s cold but no time shows after the last statement, so it is off the
critical path. The query is embedded by the warm worker in about 0 ms.

End to end, all runs (wall seconds / MB):

| Question | Before, cold | After, cold | Before, warm | After, warm |
|---|---|---|---|---|
| q1 | 13.8, 13.5, 13.8 / 1,640–1,737 | 10.3, 10.2, 10.0 / 997–1,018 | 3.7, 3.9 | 3.6, 3.5 |
| q2 | 19.7, 19.7, 19.6 / 1,861 | 16.8, 16.7, 17.3 / 1,298 | 6.6, 6.6 | 6.1, 6.5 |
| q3 | 17.5, 16.3, 17.5 / 1,832–1,926 | 11.8, 11.7, 11.8 / 1,259–1,322 | 5.5, 5.6 | 4.4, 4.6 |

The owner's own numbers without the profiler: 12–13.4 s / 1.6–1.7 GB, 18.8 s / 1.86 GB, 17.4 s / 1.92 GB cold.

### The five statements, replayed alone (cold, read-only)

| Statement | Cause | Before | After |
|---|---|---|---|
| Mail tie of the people on a page | listed every outgoing mail's recipients, whoever was asked about; with an empty page too | 2.35 s / 623 MB (20 people) | 23 ms / 1 MB; worst person (117,000 received mails) 1.58 s → 1.40 s, 623 → 104 MB |
| Word matches counted by chat | read each match's message row for its chat | 1.2–2.2 s / 75 MB | 53–158 ms / 3–27 MB, same rows |
| Count of every message hit | `search all` cuts the page itself and shows no total | up to 0.97 s / 74 MB | not run |
| Meetings: any passage with vectors | counted them all | up to 1.12 s / 32 MB | 18 ms / 0.6 MB |
| Later lane: rare words | read four FTS vocabularies whole | 0.45–0.63 s / 37–44 MB | 0.28–0.43 s / 9–11 MB, same rare set |

### A 1-bit (sign) prefilter on the owner's message vectors

The largest partition: 530,241 message vectors of one account, 523 chunks. 40 query vectors captured from real
`search all` runs of generic questions. "Exact" ranks every full vector; today's path is the int8 top 400 rescored by
the full vectors; the bit path ranks by Hamming distance over sign bits and rescores its top N.

| Bit candidates N | Share of int8 top 200 kept | Share of int8 top 400 kept | recall@10 vs exact | Same top 10 as today |
|---|---|---|---|---|
| 400 | 0.633 | 0.476 | 0.955 | 0.950 |
| 800 | 0.772 | 0.648 | 0.980 | 0.975 |
| 1,600 | 0.873 | 0.788 | 0.993 | 0.988 |
| 3,200 | 0.928 | 0.876 | 0.995 | 0.990 |
| 6,400 | 0.963 | 0.936 | 1.000 | 0.995 |

Today's path: recall@10 0.995 against exact. Bytes scanned: int8 407 MB, 1-bit 51 MB.

Cold cost of rescoring N candidates (hash lookup plus the full vector, random rows, two runs):

| N | Time | Read |
|---|---|---|
| 400 (today) | 0.18–0.26 s | 5–6 MB |
| 1,600 | 0.57–0.59 s | 17–19 MB |
| 3,200 | 0.91–1.02 s | 31 MB |

Synthetic check (530,000 clustered 768-d unit vectors, 3,000 clusters, 40 noisy-centre queries, int8 emulated as
sqlite-vec's `unit` scale): recall@10 0.972 / 0.993 / 0.995 / 0.995 / 0.997 at the same N, int8 path 1.000. Its
coverage of the int8 top 200/400 is far lower (0.37–0.69 / 0.22–0.56) than on the real vectors: the synthetic
clusters are flatter than real text embeddings, so the real-vector table is the one to trust.

### After the release (wcat 3.15.8, cli-core 3.22.7)

The same three questions on the released build, installed with `wcat upgrade`, no profiler, 2026-12-16. The store
had grown to 9.9 GB; `vector_backend: sqlite`, the embed worker warm, the reranker on. Method as above (fadvise on
`wirecat.db*`, the process tree's `read_bytes`), one discarded run first, then 3 cold and 2 warm runs per question.

```sh
python3 -I after.py queries.json 3          # queries.json stays private
python3 -I after.py queries.json 3 q2       # one question again
```

| Question | Cold, runs (s) | Cold median | Read cold (MB) | Warm (s) | Replay predicted, cold | Before, cold (no profiler) | Before, warm |
|---|---|---|---|---|---|---|---|
| q1 | 9.6, 10.0, 10.0 | 10.0 s | 1,017–1,020 | 3.0, 3.0 | 10.1 s / 1,018 MB | 12–13.4 s / 1,600–1,700 MB | 3.7 |
| q2 | 16.2, 16.4, 16.2 | 16.2 s | 1,298–1,299 | 5.4, 5.6 | 16.7 s / 1,298 MB | 18.8 s / 1,860 MB | 6.5 |
| q3 | 13.2, 11.6, 11.6 | 11.6 s | 1,248–1,324 | 4.0, 4.4 | 11.7 s / 1,322 MB | 17.4 s / 1,920 MB | 5.5 |

- **Bytes match the replay** (1,017–1,020 / 1,298–1,299 / 1,248–1,324 MB against 1,018 / 1,298 / 1,322): the
  released statements read what the SQL-level replay read. Bytes are the clean comparison, since the profiler does
  not change reads.
- **Times are not like for like with the replay.** The replay's before and after both ran under the profiler, which
  adds time to every statement; these runs have none. Against the owner's own unprofiled before, the release saves
  2.0–3.4 s on q1, 2.6 s on q2 and 5.8 s on q3; the replay predicted 3.6, 2.9 and 5.7 s.
- Warm: 3.7 → 3.0 s, 6.5 → 5.5 s, 5.5 → 4.2 s (medians of 2; the replay predicted 3.5, 6.25 and 4.45).
- q2 was noisy in the first two batches: of six cold runs three took 16.4–16.6 s and three 26.1–38.1 s (1,172–1,302
  MB), and one warm-up 23.9 s. The owner's five-minute notes and mail import ran during one of the slow runs and a
  Drive mirror sync had just ended before another; the cause of the third is not known. The row above is a third
  batch, run right after an import finished.

### Round 2: the words lane and the named chat (cli-core #3977)

Why: after 3.22.7 the words lane was the largest stage left. The q2 page alone took 3.7 s and 247 MB cold. Separately,
`namedChat` read only wcat's notes account, so it could never name a messenger chat. Question: which statements
read rows only to drop them, and can they be fixed without a store migration? Decision: what to ship in cli-core.

What the per-statement profile found, all on the installed 3.15.8 (cli-core 3.22.7):

- **q2's page read every candidate's row.** q2 is a question about the owner's own messages, so it holds a `from:me`
  filter, `m.outgoing = 1`. The scope index (`messages_by_id_scope`) holds no `outgoing`, so `pageFromCut` placed
  the 19,000 candidates without the filters. Every cut came up short (300 of them are the owner's), and the last
  step paged all 19,000 by reading their rows. The fix tests `outgoing` with one exact seek per candidate in
  `messages_by_chat_id_outgoing_sender_identity_id`, keyed by the chat, sender and id the scope index holds. The
  candidates are then placed in scope, and only the 300 rows kept are read.
- **Mail read every matching mail's body to check its sender.** A word that may name a mail's person adds a set:
  mails that hold another word of the question and are from or to that person. Messages already read that set from
  the scope index; mail read each mail's row, body included. With a common word in the question that was 8,000
  mails. The fix reads `emails_by_id_scope`. A set that tests the mail's time still reads the row: the index has no
  `coalesce(sent_at, received_at)`.
- **`namedChat` dropped the search's `source: "all"`**, so it read only the account running (wcat's notes). It now
  reads the accounts the search reads. The chat it names is searched with its account, because across accounts a
  bare chat id can belong to another one.

No index and no migration were needed. Replayed alone, cold, read-only (two runs each, the same ids before and after):

| Statement | Before | After |
|---|---|---|
| q2: last page of the words lane (`from:me`) | 2.4–3.4 s / 194 MB | 0.36–0.39 s / 55 MB |
| q2: mail candidates with the person set | 1.24–1.25 s / 101 MB | 0.19 s / 56 MB |
| q3: mail candidates with the person set | 1.21–1.29 s / 319 MB | 0.28–0.29 s / 72 MB |
| q1: named chat, count by chat over every messages account (new work) | 0.03 s / 2 MB (notes only) | 0.33–0.78 s / 36 MB |
| q3: named chat, the same | 0.06 s / 8 MB (notes only) | 0.47 s / 42 MB |

The named-chat counts are new reads: the fix makes the lookup do the work it always should have done. In these three
questions no chat passes its tests (the top private chat holds under 5 % of the word's uses, or under twice the next
one), so the output does not change.

End to end, the branch's SQL replayed in the installed build (`PROF_EMULATE2=1`), profiled. Five profiled runs per
question and side: 3 cold and 2 warm, interleaved. Stage medians of the 3 cold runs, seconds / MB read:

| Stage | q1 before → after | q2 before → after | q3 before → after |
|---|---|---|---|
| Messages by words and discovery | 2.29 / 122 → 1.98 / 96 | 6.33 / 344 → 3.91 / 201 | 2.94 / 396 → 1.91 / 128 |
| Chat named in the question | 0.03 / 2 → 0.20 / 28 | not run | 0.06 / 8 → 0.36 / 33 |
| **Read, whole run (median)** | **1,028 → 1,025 MB** | **1,292 → 1,175 MB** | **1,343 → 1,084 MB** |

`wcat search all --compact` printed the same bytes in all ten runs of each question, before and after.

- **Bytes are the clean comparison.** The one-minute load was 8.6–17.3 during these runs (other agents' builds), and
  the int8 scan alone swung from 3.4 to 6.2 s between identical q2 runs. End-to-end times from this round say
  nothing; the stage times above come from the same runs and are noisy too.
- **q1 barely changes:** its words lane saves 26 MB, and the named-chat count now reads 26 MB more.
- **The q2 replay over-counts "after".** Only the last page is replayed. The unscoped placing (52 MB cold, mostly the
  same word-index pages the scoped one reads) and two short cut pages still run in the replay but not in the branch.

```sh
python3 -I run.py queries.json q2 cold out PROF_EMULATE2=1 PROF_ACCOUNTS=accounts.json   # accounts.json: private
PROF_FULL=100 ... ; node ab.mjs <out>.full <n> <orig|placed-scope-out|placed-noscope|email-people>
PROF_FULL=-1 ... ; node ncreplay.mjs <out>.full <n> accounts.json    # namedChat's count over every account
```

#### Round 2 after the release (wcat 3.15.9, cli-core 3.22.8)

The released 3.15.8 and 3.15.9 builds, run side by side with no profiler on 2026-12-17. 3.15.9 was installed with
`wcat upgrade`. 3.15.8 was installed with npm into a temporary folder and run through its own `wcat-wirecat`
binary. The store was 10.1 GB. The batches alternated: 3.15.8, 3.15.9, 3.15.8, 3.15.9. Each batch was a discarded
warm-up, then 3 cold and 2 warm runs per question. Medians are over the 6 cold and 4 warm runs. The one-minute load
was 4.2–14.7, from other agents' test suites.

| Question | Cold, 3.15.8 → 3.15.9 | Read cold, 3.15.8 → 3.15.9 (median) | Warm, 3.15.8 → 3.15.9 |
|---|---|---|---|
| q1 | 11.3 → 11.3 s | 1,029–1,041 → 964–1,031 MB (1,040 → 1,014) | 4.5 → 5.4 s |
| q2 | 18.5 → 15.7 s | 1,291–1,324 → 1,091–1,175 MB (1,305 → 1,165) | 8.2 → 6.9 s |
| q3 | 14.4 → 13.3 s | 1,269–1,338 → 1,071–1,118 MB (1,331 → 1,076) | 5.6 → 6.0 s |

```sh
python3 -I after.py queries.json 3                                   # the installed build
WCAT="<dir>/node_modules/.bin/wcat-wirecat --wcat-dispatch" python3 -I after.py queries.json 3   # an older one
```

- **Bytes fell as the replay predicted.** q2 read 140 MB less (median) and q3 255 MB less. q1 is about level: its
  words lane reads less, and the named-chat lookup now reads 26–28 MB more. One profiled cold run per question on
  3.15.9 read 94, 202 and 146 MB in the words lane. The replay predicted 96, 201 and 128 MB.
- **Cold time:** q2 is 2.8 s faster and q3 1.1 s. q1 is level. Some runs of each build took 26–35 s, at random. Those
  runs moved no median here, but the load is too high for a difference under a second to mean anything.
- **Warm:** q2 is 1.3 s faster. q1 and q3, the two that now run the named-chat lookup, are 0.4–0.9 s slower. Its
  statements take 34–37 ms warm (226 of them, mostly one chat-kind lookup per chat until two private chats are
  found). Most of that difference is load, not the lookup.

## What it showed

- The vector index is not where most of a cold search goes. int8 already reads 1 byte per dimension; the scan is
  2.4 s of 10–17 s after the fixes, and the rescore another 1.7–2.9 s of random 3 KB reads.
- A bit prefilter trades scan bytes for rescore reads. At the depth that keeps today's answers, the two nearly cancel
  on a cold disk; warm, the scan is 1.0 s for all lanes and bits would cut most of that, but not cold time.
- The same pattern as the earlier cold pages: statements whose plans look fine read whole lists to keep a few rows.
  The page's people ties ran for an empty page and read 330–600 MB.

## What is left

- Messages by words and discovery, after round 2: 96–201 MB cold. Left in it are the candidate placing over the
  word index (about 52 MB for q2), `chatCompleteness` (0.3 s / 12 MB) and the own-messages keys of `from:me`
  (0.25 s / 22 MB).
- The int8 scan (2.4 s / 630 MB) and the rescore (1.7–2.9 s); the rescore could read fewer full vectors.
- JavaScript between statements: 1.4–3.1 s.
- The named-chat lookup now reads every messages account: 0.2–0.5 s and 26–33 MB more cold, for q1 and q3.
- The mail tie for the owner's own person still takes 1.4 s cold; an index on outgoing mails would need a migration.

## Not measured

- A branch build end to end (not allowed on the real store); the "after" is the SQL-level replay above, checked end
  to end on the released build.
- The released build's stages: it ran without the profiler, so only its totals are known.
- vec0's own Hamming scan speed: no bit index was built. The bit ranking ran in JavaScript.
- Other stores, other machines, the LanceDB backend.
