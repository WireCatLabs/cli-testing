# Search all on the owner's store: where the time goes

Measured on the owner's real store, offline and read-only for the store's data; totals only here. The queries,
hits and per-query names are not published (cli-testing rule 3).

## Why it was run

The owner tried WireCat for finding leads in Telegram. On his own store `wcat search all '<a lead question>
date>=…' --compact` took 15–23 s while other agents loaded the machine, and 5–6 s later; `--only messages` took
0.6–2.7 s. Each source alone: mail 2.8 s, notes 3.4 s, meetings 1.3 s, the others 0.6–1 s. The questions: are the
sources searched one after another, is a model loaded per source, is meaning search run on every source, is the
`later` expansion expensive, and what would make `search all` fast enough to use. The answer decided which changes
went into cli-core ([#3933](https://github.com/WireCatLabs/cli-core/pull/3933)) and which went to the owner as a decision.

## Answer

1. **The 15–60 s runs are a cold file cache: one search reads 2.1–2.9 GB from disk.** Right after a reboot,
   or once other work pushed the store out of memory, every run read 2.1–2.9 GB (`ru_inblock`). The same query warm
   read nothing. Search by meaning is a brute-force scan in sqlite-vec: it reads every vector of the partition it
   searches. The Telegram account's message partition holds 433 chunks of 1,024 vectors of 768 floats, 1.36 GB, and
   its conversation partition 0.32 GB; `--only messages` cold read 1.66 GB alone. The disk delivered 280–480 MB/s
   for this read pattern (one reader; four parallel readers reached about 940 MB/s), so those bytes alone cost
   4–6 s. A memory map (`mmap_size`) did not change it (4.8–5.0 s against 4.7–6.0 s for the 1.36 GB).
2. **On the installed wcat 3.12.2, most warm time was one contacts query per name-like word: 4.4–7.2 s each.**
   A question in plain words looks for a person it may name; each word of 4+ letters ran the contacts query on the
   Telegram account. This is the query cli-core 3.20.5 fixed (#3905,
   [person-lane-latency](../person-lane-latency/README.md)); wcat 3.12.2 still ships cli-core 3.20.3. A question with
   a field (`date>=`) is not plain, so the owner's first query never hit it, and his 5–6 s warm number is the
   search without it. With the fix (wcat 3.12.5) plain questions went from 10–24 s to 5.2–6.0 s warm, and from
   30–49 s to 26–32 s cold; the cold time left is the disk reads of point 1.
3. **The sources do run one after another, but running them at once would not save the time.** cli-core reads the
   store through `node:sqlite`, which is synchronous on the one JavaScript thread: lanes started together with
   `Promise.all` still read one statement at a time. Overlap needs worker threads with a connection each. The cold
   floor would then be the messages lane alone (about 10 s cold, 1.66 GB), and the reads compete for the same disk.
4. **The model is loaded once per search**, shared by every lane (`runEmbedders`), and closed at the end; each lane
   embeds the query text again (not timed apart). **Meaning search runs on every lane that has vectors.** **`later`
   costs about 60 ms** (`withLater`, warm).
5. **Of the 5–6 s left warm on 3.12.5, two costs stood out, and cli-core now removes both**
   ([#3933](https://github.com/WireCatLabs/cli-core/pull/3933)). The rest is spread over many statements, none over
   0.6 s (table below):
   - The organizations lane counted each organization's members through the links' `from_type` index: 1.03 s per
     search on this store (5,140 organizations, 65,859 links), 0.01 s on the `to_type, to_id` index, same counts.
   - Mail found by meaning is mapped to its email by cutting its thread again, and that cut flattened every earlier
     email once per reply. On the 200 longest threads of the owner's mail (11,265 emails): 6.1 s → 0.71 s; on the
     2,000 longest: 7.8 s → 1.5 s, with the same pieces in every thread. In one search it was about 1.8 s of CPU.

## Setup

- Machine: AMD Ryzen AI 9 HX 370 (24 threads), 59 GB RAM, NVMe (ext4 on `/home`), Linux 7.0, Node v24.19.0.
  **Shared**: other agents ran tests and benchmarks; the one-minute load is in every row (2–6 during these runs).
- Store: the owner's `wirecat.db`, 10.0 GB, store version 92, 4 KB pages, EmbeddingGemma vectors (696,851 in the
  768-float index).
- Builds: the installed wcat 3.12.2 (cli-core 3.20.3), and wcat 3.12.5 (cli-core 3.20.6, the newest release that
  does not migrate a version 92 store) installed with `npm install --ignore-scripts` in a scratch folder.
  wcat 3.12.6+ (cli-core 3.20.11+) migrates the store to versions 93–94, so it was not run on the owner's store.
  No branch build opened the store (cli-core's rule 2); the two cli-core changes were measured at the statement and
  function level instead (rows below).
- Cold: before each cold run the store and the model files were dropped from the page cache with
  `posix_fadvise(DONTNEED)` (no root needed). Warm: one unmeasured run first.
- 5 queries the owner would type for lead search (Q1 has a `date>=` field; Q2 is one rare word; Q3–Q5 are 2–4
  words), 3 runs each, cold and warm.

Commands:

```sh
python3 -I measure.py <queries file> "" cold,warm 3 > matrix-3122.csv
WCAT_CMD="node <scratch>/node_modules/@wirecat/wirecat/dist/bin/wcat-wirecat.js" \
  python3 -I measure.py <queries file> "" cold,warm 3 > matrix-3125.csv
python3 -I measure.py <one query> "messages;mail;notes;…" cold 1        # each lane alone
WIRECAT_SQL_SLOW_MS=150 wcat search all '<query>' --compact            # statements over 150 ms, shapes only
sqlite3 -readonly <store> < organizations-members.sql
node mail-cut.ts <old mail-text.ts> <new mail-text.ts> <store> 200
```

[measure.py](measure.py) prints one CSV row per run (wall, CPU, disk read, load, hits). [mail-cut.ts](mail-cut.ts)
runs synthetic reply chains always and the store's longest threads when given a store, read-only.
[organizations-members.sql](organizations-members.sql) times the member count both ways.

## Results

### Search all, 5 queries × 3 runs (median seconds, disk read per cold run)

Median of 3 runs, range in brackets. 3.12.2 is the installed wcat (cli-core 3.20.3); 3.12.5 carries the contacts
fix (cli-core 3.20.6). **3.12.5 keeps its embedding model in a warm worker process between runs**, so its rows,
cold ones too, skip the model load that 3.12.2 pays in every run; part of the gap, mainly in Q1, is that and not
the code.

| Query | 3.12.2 cold s | 3.12.5 cold s | 3.12.2 warm s | 3.12.5 warm s | Cold read GB | Load |
|---|---|---|---|---|---|---|
| Q1 | 22.1 (19.7–34.0) | 19.5 (19.4–27.4) | 4.2 (3.3–4.4) | 3.2 (3.0–4.7) | 2.1–2.3 | 2.5–5.6 |
| Q2 | 29.7 (27.8–31.7) | 25.9 (24.9–42.5) | 10.0 (10.0–11.5) | 5.4 (5.4–5.5) | 2.3–2.9 | 2.7–5.6 |
| Q3 | 49.1 (38.4–61.8) | 30.0 (29.8–33.0) | 18.2 (18.0–18.5) | 5.2 (5.1–5.3) | 2.3–2.9 | 2.8–6.1 |
| Q4 | 47.5 (43.5–50.5) | 28.0 (25.2–30.9) | 23.7 (23.2–24.0) | 5.2 (5.2–5.3) | 1.3–2.9 | 3.4–5.9 |
| Q5 | 44.6 (43.0–51.9) | 31.7 (29.9–32.6) | 18.9 (18.9–19.2) | 6.0 (5.8–6.4) | 2.6–2.7 | 2.6–3.6 |

The 1.3 GB Q4 cold row (3.12.5, run 3) overlapped a profiling run that read the same pages; treat it as partly
warm. Each run returned 10 hits.

Where the 5 s warm on 3.12.5 goes (Q4, one run, `WIRECAT_SQL_SLOW_MS=0`): 3.2 s in SQL, spread over many
statements. The largest are the organizations member count (0.68 s, fixed in #3933) and 36 vector scans (0.58 s
together); no other statement passes 0.35 s. The rest is process start (about 0.5 s), the query embedding and
JavaScript. On Q2 the mail thread cut added about 1.8 s of CPU (fixed in #3933).

### Each lane alone, cold, Q1 (installed 3.12.2)

| Lane | Wall s | Disk read MB |
|---|---|---|
| messages | 10.9 | 1,664 |
| notes | 7.7 | 293 |
| mail | 4.7 | 316 |
| meetings | 1.2 | 16 |
| events | 0.7 | 10 |
| each of the other 11 | 0.4 | 1 |

Notes read 293 MB for Q1 because its `date>=` field makes the notes lane score every chunk of every note in the
period (23,638 vectors read from `embeddings` by hash, scattered on disk); a query without a field uses the vector
index instead.

### The two cli-core changes, on this store

| What | Before | After | Same answer |
|---|---|---|---|
| Organizations member count, 5,140 organizations (sqlite3, warm) | 1.03 s | 0.01 s | yes, same sum |
| Cutting the 200 longest mail threads (11,265 emails) | 6,066 ms | 709 ms | yes, 0 of 200 differ |
| Cutting the 2,000 longest mail threads (26,596 emails) | 7,829 ms | 1,519 ms | yes, 0 of 2,000 differ |
| Slowest single thread (68 emails) | 477 ms | 76 ms | yes |

Synthetic reply chains (each email quotes the one before it in full), median ms:

| Emails | Characters | Before | After |
|---|---|---|---|
| 20 | 111,415 | 8.1 | 2.4 |
| 50 | 1,015,650 | 172 | 15.5 |
| 100 | 6,223,375 | 2,335 | 67 |

The pieces were the same in every chain.

## What it showed

- Cold runs are dominated by bytes, not by code: 2.1–2.9 GB per search, 1.36 GB of it one vector partition. No
  change in the order or concurrency of lanes removes those bytes. What would: a smaller vector index read first
  (int8 is 4x smaller; the [bit index](../bit-vector-index/README.md), about 20x smaller, needs a rescore depth
  that made it slower warm, but it was never measured cold, where the bytes decide), a date or chat filter passed
  into the vector scan, or keeping the store warm. Each is a store change for the owner to decide.
- Warm runs on the owner's installed wcat are dominated by the contacts query that cli-core 3.20.5 already fixed:
  updating wcat takes plain questions from 10–24 s to 5.2–6.0 s. The update also migrates the store to version 94.
  Of what is left, the organizations count and the mail thread cut are fixed in #3933, which reaches wcat with the
  next cli-core release and a wcat bump.

## Unrelated hits for a one-word query (FIND-7)

The owner saw people and a language-lesson transcript among the hits for one rare word, and asked to fix it only if
search does not get worse: he would rather keep the noise than lose real hits.

- **What finds them: meaning search, not the trigram or typo indexes.** Of the first 30 hits of Q2 (wcat 3.12.2),
  25 hold the word. The other 5 carry `found_by: ["meaning"]` alone: 3 people (the person lane's vectors) and 2
  meeting transcript passages. None came from a corrected spelling or a word start.
- **Why they are there:** EmbeddingGemma has no similarity floor in cli-core (`meaningFloor` is 0 for it), so each
  meaning lane hands its nearest records to the merge whatever their cosine. For a rare word the nearest short
  records (a name) are near by spelling, not by sense.
- **No change ships.** A Gemma floor is the only lever that drops them, and no Gemma floor was ever measured. The
  only floor measurements are for e5-small, and there a floor could not separate noise from answers: unrelated
  items scored 0.84–0.91 against a median of 0.878 for the targets ([tracker-meaning](../tracker-meaning/README.md)),
  and no cosine floor kept the answers while dropping hits for questions with no answer
  ([local-documents](../local-documents/README.md)). That suggests, without proving it for Gemma, that a floor
  would cost answers. Dropping meaning hits from the person or meeting lanes would lose the paraphrase hits those
  lanes exist for. The owner's rule needs proof that recall does not drop, and no run shows a variant that keeps
  it, so nothing changes. Measuring a Gemma floor on the search-quality fixtures is the next step if the noise
  matters more later.
- **What the owner can do now:** `--exact` skips meaning search. The same query with `--exact` returned 30 hits, 29
  holding the word and none found by meaning.

## What was not measured

- End-to-end `search all` with the two cli-core changes on the owner's store: a branch build may not open it, and
  the release that carries them migrates the store. The statement and function rows stand in for it.
- wcat 3.12.6+ end to end, for the same reason.
- Worker-thread lanes, an int8 index, or a filter pushed into the vector scan: proposals only.
- The cost of embedding the query once per lane.
- 3.12.5 keeps an embedding worker warm between runs (its design); 3.12.2 loads the model in each run.
