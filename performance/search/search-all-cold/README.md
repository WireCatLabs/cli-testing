# Search all with a cold file cache: what made it slow

## Why we ran it

The [search-all-quick re-run after P3](../search-all-quick/README.md#after-p3-quick-mode-read-only-search-and-a-warm-process)
found that a cold file cache got much slower after the search parity work:

- quick 3-letter searches took 969 ms p50 cold, against 198 ms in the baseline;
- 32 of 50 default searches stopped at the 2 s time limit;
- a probe of one lane at a time gave notes 0.5 s, events 0.3 s, meetings 0.25 s and tracker 0.2 s, and messages or
  mail alone reached 2 s;
- the people lane (`people.list`) took up to 11 s cold for `ana` and `mar`, and 2–50 ms warm.

The questions: which change made cold searches slower, why `people.list` takes 11 s cold, whether lanes run in
parallel, and what the smallest fix for each cause is. The answer decides which fixes go into cli-core before Desktop's
Ctrl+K moves to `--quick`. This is a diagnosis: no cli-core change was made.

## The answer

- **P2 made cold searches slow** ([#3492](https://github.com/WireCatLabs/cli-core/pull/3492), `89dff493e`). A
  3-letter query now matches the start of a word. For `ana` the messages lane has 3,154 candidates instead of 0, and
  the mail lane 2,464 (12% of all mail). The search reads the row of every candidate before it keeps 20. Bytes read
  from the disk per cold search went from 11.7 MB to 37.5 MB p50, and time from 95 ms to 416 ms p50.
- **P3 added the people lane** ([#3506](https://github.com/WireCatLabs/cli-core/pull/3506), `977a0e1d7`). Its "chat"
  tie reads every message of a sender who has no qualifying private chat: 37 MB alone, the largest single lane. On
  this store nobody has one, so it is the worst case. With a covering index the same query reads 1.8 MB and takes
  12 ms instead of 0.9 s. When people kinds are not stored (after a sync), two more statements read every mail and
  message of the matched people: 45 MB, with or without the index.
- **The 969 ms and 11 s figures are those bytes on a slow disk moment.** On this machine a cold random 4 KiB read took
  127–134 µs at some moments and 1.5–2.3 ms at others, within the same hour. The bytes read do not change; the time does.
  At 2 ms per read the mail lane alone took 6–8 s and the people lane 7 s.
- **Not causes:** P1's title trigram tables (`2cf0e199b`, store version 81), P4a, P4b, the meetings PR and P3's
  read-only open. Each kept the bytes read within 1.3 MB of the commit before.
- **Lanes run one after another.** Each lane awaits the one before it, and `node:sqlite` is synchronous on one
  connection, so a `Promise.all` would not overlap them either.

## Setup

Measured 2026-11-30 on cli-core `main` from `3e19f1118` (3.4.1) to `977a0e1d7` (P3, #3506), on the same seeded
175 MB synthetic store as [search-all-quick](../search-all-quick/README.md). Scripts: [cold.ts](cold.ts),
[plans.ts](plans.ts) and [kinds.ts](kinds.ts) in this folder. Raw tables: [results/](results/).

- Machine: AMD Ryzen AI 9 HX 370, 24 threads, 59 GB RAM, NVMe disk, Linux 7.0, Node 24.19.0 (`node:sqlite`, SQLite
  3.53.3). Shared with other agents' jobs; the CPU sensor read 88 °C during the slow-disk period.
- Store: the bench's own generator, `bench/search-all-quick/bench.ts` as of cli-core `2abc4e036`, cut off after the
  store is written. The same generator ran at every commit, so every commit has the same rows (seed 42, scale 1):
  100,400 messages in 100 chats, 20,300 mail, 1,000 notes, 2,200 documents, 3,100 events, 200 meetings, 1,013 tracker
  items, 500 deals and 59 people. Each commit built its own store with its own code, because a newer store version
  cannot be opened by older code.
- Drained: after the build, a writable open filled every word and stem index and ran upkeep, then one writable search
  of each query drained the document and event queues (searches before P3 did that). No rows wait in a queue. The
  [P3 bench store as it was written](results/p3-bench-store-as-is.md) (1,000 rows waiting, people kinds not worked out)
  was measured too.
- Cold: before each search the store file is pushed out of the OS file cache with `dd if=<store> iflag=nocache
  count=0`, which is `posix_fadvise(POSIX_FADV_DONTNEED)` and needs no root. `fincore` showed 0 bytes cached after it.
  Code, Node and the dictionaries stay cached.
- A search: cli-core's `searchAll` from `dist/`, called as wcat calls it (`notes:internal`, every messenger account,
  meeting scopes personal and work, limit 20), on a read-only open, timed from open to close. "MB read" is
  `read_bytes` from `/proc/self/io`: what the process read from the disk, not from the cache. Each search runs cold,
  then once more warm.
- Queries: the bench's 50 three-letter word starts (`start3`), modes default and `--exact`, plus quick at P3. One lane
  at a time (`only: [lane]`): `ana`, `mar`, `inf`, `val`, `pay`.
- Local patches, for the comparisons only: the `no-limit-*` runs raise `QUERY_LIMITS.milliseconds` from 2,000 to
  60,000 in `dist/search/lucene/types.js`, so a slow moment cannot cut a search short and hide bytes. Fix 1 is the
  one-character change in `dist/services/search-all.js`; fix 2 is the index added to a copy of the store with
  `node:sqlite`. Every patch was undone after its run.
- Isolation: a throwaway `HOME` and `XDG_*` folders, `WIRECAT_STATE_DIR` and `MESSAGING_STORE` inside the work
  folder, `DBUS_SESSION_BUS_ADDRESS=disabled:`. No real account or store was opened.

### How to run it

In a clone of cli-core of its own (the script checks out commits in it with `--force`):

```sh
node cold.ts bisect --core /abs/cli-core-clone --work /abs/work-folder \
  --commits 3e19f111,2e120376,89dff493,2cf0e199,af6c9869,57a63e1e,8e5449eb,ee73f162,977a0e1d
node cold.ts report --work /abs/work-folder --commits 3e19f111,2e120376,89dff493,2cf0e199,af6c9869,57a63e1e,8e5449eb,ee73f162,977a0e1d
node cold.ts latency --dir /abs/work-folder/bench-977a0e1d       # the disk's cold random-read time right now
node plans.ts --core /abs/cli-core-clone --dir /abs/work-folder/bench-977a0e1d
node kinds.ts --core /abs/cli-core-clone --dir /abs/work-folder/bench-977a0e1d   # quick hits by kind, warm
```

Each commit takes about 5 minutes: install, build, a 60 s store build and the measurement. The work folder needs about
550 MB per commit. Add `--quick` at P3 and later for the quick mode, and `--as-is --bench-commit 977a0e1d` to measure
the P3 bench's own store without the drain.

## Results

### Each merge commit, the whole search, start3 (50), default mode

All rows ran in one session (`results/bisect-session1.md`), one commit after another. Bytes read are stable across
runs; times are not (see the disk below).

| commit | change | cold ms p50 / p95 | cold MB read p50 / p95 | warm ms p50 / p95 | `--exact` cold ms p50 |
| --- | --- | --- | --- | --- | --- |
| `3e19f1118` | baseline (3.4.1) | 107 / 146 | 11.7 / 13.2 | 55 / 73 | 52 |
| `2e120376c` | P4a, typos and word forms | 95 / 114 | 11.7 / 13.2 | 47 / 55 | 47 |
| `89dff493e` | **P2, word starts from 3 letters** | **416 / 555** | **37.5 / 49.7** | 94 / 125 | 51 |
| `2cf0e199b` | P1, title trigram tables (v81) | 469 / 747 | 36.3 / 49.1 | 109 / 184 | 44 |
| `af6c9869e` | more only when words find more | 437 / 569 | 36.4 / 49.1 | 92 / 124 | 42 |
| `57a63e1eb` | P4b part 1 | 437 / 567 | 36.6 / 49.1 | 88 / 114 | 42 |
| `8e5449ebe` | P4b part 2 | 449 / 568 | 36.7 / 49.3 | 90 / 127 | 43 |
| `ee73f1623` | meetings by title and participant | 437 / 567 | 36.7 / 49.3 | 91 / 121 | 44 |
| `977a0e1d7` | **P3, quick, read-only, new lanes** | 1,005 / 1,486 ¹ | 38.0 / 59.6 | 105 / 223 | 110 |

¹ Measured last, when the disk had turned slow. Re-run later in one session with `ee73f1623`, the two gave 928 / 1,207
ms (36.7 / 49.3 MB) and 1,087 / 1,761 ms (38.0 / 59.6 MB): P3 adds about 150 ms p50 and 500 ms p95 at that disk speed
([session2-ee73f162.md](results/session2-ee73f162.md), [session2-977a0e1d.md](results/session2-977a0e1d.md)).

One search of 50 stopped at the 2 s time limit at `2cf0e199b` (`рел`) and one in the session 2 run of `977a0e1d7`
(`inf`); none at the other commits. The tables in `results/` count only lanes skipped by the limit in their
"time-limited" column, so they show 0 there; [cold.ts](cold.ts) now counts both. The P3 bench's 32 of 50 fits the
slow disk below.

### One lane at a time, cold, p50 of 5 queries, default mode

| commit | messages | mail | notes | events | meetings | tracker | people |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `3e19f1118` | 27 ms, 1.4 MB | 20 ms, 1.0 MB | 28 ms, 7.1 MB | 14 ms, 0.7 MB | 46 ms, 3.2 MB | 21 ms, 1.6 MB | — |
| `2e120376c` | 24 ms, 1.4 MB | 19 ms, 1.0 MB | 25 ms, 7.1 MB | 12 ms, 0.7 MB | 40 ms, 3.2 MB | 18 ms, 1.6 MB | — |
| `89dff493e` | 171 ms, 12.5 MB | 358 ms, 27.1 MB | 38 ms, 7.2 MB | 27 ms, 2.6 MB | 48 ms, 3.2 MB | 18 ms, 1.6 MB | — |
| `2cf0e199b` | 201 ms, 12.6 MB | 358 ms, 27.2 MB | 56 ms, 6.1 MB | 31 ms, 2.9 MB | 56 ms, 3.4 MB | 23 ms, 1.5 MB | — |
| `af6c9869e` | 170 ms, 12.6 MB | 322 ms, 27.2 MB | 53 ms, 6.1 MB | 31 ms, 2.9 MB | 44 ms, 3.4 MB | 20 ms, 1.5 MB | — |
| `57a63e1eb` | 168 ms, 12.6 MB | 417 ms, 27.3 MB | 76 ms, 6.1 MB | 48 ms, 2.9 MB | 72 ms, 3.4 MB | 19 ms, 1.5 MB | — |
| `8e5449ebe` | 170 ms, 12.6 MB | 341 ms, 27.3 MB | 54 ms, 6.1 MB | 31 ms, 2.9 MB | 45 ms, 3.4 MB | 20 ms, 1.6 MB | — |
| `ee73f1623` | 173 ms, 12.6 MB | 330 ms, 27.3 MB | 52 ms, 6.1 MB | 29 ms, 2.9 MB | 47 ms, 3.4 MB | 19 ms, 1.6 MB | — |
| `977a0e1d7` | 409 ms, 12.6 MB | 790 ms, 28.6 MB | 125 ms, 6.2 MB | 69 ms, 3.0 MB | 78 ms, 3.5 MB | 34 ms, 1.7 MB | 848 ms, 37.3 MB |

The other lanes of P3 (crm, business, tags, projects, organizations, memories, posts) read 0.7–1.0 MB each, 10–25 ms.

### The disk

`node cold.ts latency` reads 500 random 4 KiB pages of the evicted store. Over the session it gave:

| when | per read | 37 MB (the people lane) at that speed, calculated |
| --- | --- | --- |
| calm | 127 µs | about 1.2 s |
| slow | 1.5–2.3 ms | about 16–22 s |

The last column is arithmetic (9,500 reads of 4 KiB times the read time), not a measurement. At the slow moment
the same searches took 4 to 15 times longer with the same bytes read: the mail lane read 24.9–35.6
MB in 6.2–8.2 s with the time limit lifted, and the people lane read 36.7 MB in 7.1 s. In a calm moment the people
lane read the same 36.7 MB in 0.8 s. So the 11 s in the P3 probe is the people lane's 37 MB on a slow disk. This is an
interpretation: the P3 run did not record the disk speed. Why the disk slowed was not found: the disk queue was empty
and other processes read almost nothing; the CPU was hot (88 °C) and the governor was `powersave`.

## The causes

### 1. P2: a word start reads every candidate row (messages, mail)

[`wordStart`](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/search/stem.ts#L38)
with `START_LETTERS` 3 makes a 3-letter query that is the whole query a prefix match (`ana *`)
([lucene-fields.ts:268](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/store/sqlite/lucene-fields.ts#L268)).
Before P2 a word needed 4 letters to match as a start, so `ana` matched only the whole word.

Candidates in the word index, counted on the drained store:

| query | messages, whole word | messages, word start | mail, whole word | mail, word start |
| --- | --- | --- | --- | --- |
| `ana` | 0 | 3,154 | 0 | 2,464 |
| `mar` | 0 | 6,572 | 0 | 5,030 |
| `val` | 0 | 6,722 | 0 | 4,985 |
| `inf` | 0 | 5,287 | 0 | 3,463 |
| `pay` | 0 | 6,864 | 0 | 4,300 |

The plan of the messages statement ([plans-977a0e1d.md](results/plans-977a0e1d.md)) materializes every candidate,
then reads each one's row by its id, before the filters, the order and the limit of 20:

```text
3/0 MATERIALIZE d
15/12 SCAN message_words VIRTUAL TABLE INDEX 64:M2
28/25 SCAN message_stems VIRTUAL TABLE INDEX 64:M2
352/0 SCAN d
356/0 SEARCH m USING INTEGER PRIMARY KEY (rowid=?)
```

3,154 candidates times one 4 KiB page each is 12.3 MB; the lane read 12.6 MB for `ana`. Mail rows hold the body, so
mail reads about 10 KiB per candidate (24.9 MB for 2,464). The ids are spread over the whole table, so every read is a
random read: no read-ahead helps.

In quick mode, 1–2 letters already search only the newest 2,000 rows
([search-all.ts:414](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/services/search-all.ts#L414),
`QUICK_NEWEST_ROWS`). That window is pushed into the word-index subqueries it builds (`AND rowid > floor`, 4 of the 14 `MATCH`
clauses for `an`), so far fewer rows are read: `an` quick read 1.7 MB in messages, against 12.6 MB for `ana`. Three letters do not get the window.

### 2. P3: the people lane's "chat" tie reads every message of each sender

P3 added `people` to `search all`
([search-all-records.ts:94](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/services/search-all-records.ts#L94)).
`people.list` works out why each matched person is shown (`shownReasons`). Its "chat" tie asks whether the identity
wrote in a private chat
([person-ties.ts:41](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/store/sqlite/person-ties.ts#L41)):

```sql
EXISTS (SELECT 1 FROM messages s JOIN chats c ON c.id = s.chat_id
        WHERE s.sender_identity_id = l.identity_id AND s.outgoing IS NOT 1 AND c.kind = 'dialog' AND …)
```

The plan:

```text
SEARCH s USING INDEX messages_by_sender_identity_id (sender_identity_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
```

The index holds only `sender_identity_id`, so SQLite reads the message row of every message the sender wrote to learn
`outgoing` and `chat_id`. `EXISTS` stops at the first message in a qualifying private chat; for someone with none it
never stops and reads all their messages. Here nobody has one, so the 7 messenger senders' 100,000 messages are all
read: 38.4 MB, 905–966 ms cold in a calm moment.

This store is the worst case, for two reasons in the bench generator:

- it writes one-to-one chats as kind `private`, which is not a cli-core chat kind (`ChatKind` is `dialog`, `group`,
  `channel`, `saved` or `unknown`), so no chat matches `c.kind = 'dialog'`;
- with those 25 chats set to `dialog` on a copy, none qualifies either: in each one either every message is outgoing or
  the owner never wrote. The statement still found no one and read 38.8 MB (3.0 s cold, on the slow disk).

On the owner's store, a sender who writes only in groups, or in a private chat the owner never answered, reads all
their messages the same way. Most senders in a large group are such people, so the cost is likely similar or larger
there (a hypothesis: not measured).

With `CREATE INDEX … ON messages (sender_identity_id, outgoing, chat_id)` on a copy, the same statement read 1.8 MB in
12 ms cold, with the same rows. The whole people lane then read 1.3 MB in 18 ms p50 cold, against 37.3 MB.

When the stored people kinds are not current (the P3 bench store as written: 59 of 59 people with no kind), a
read-only search cannot store them and takes the in-memory path
([people-list.ts:750](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/store/sqlite/people-list.ts#L750)).
That path read 44.6 MB, against 37.3 MB with kinds stored, and the covering index does not help it: with the index
it still read 44.9 MB ([no-limit-p3-bench-store-as-is-with-index.md](results/no-limit-p3-bench-store-as-is-with-index.md)).
Two statements do it ([plans-p3-bench-store-as-is-with-index.md](results/plans-p3-bench-store-as-is-with-index.md)):
the mail counts read every mail of the matched people with its headers (`SEARCH e USING INDEX
emails_by_from_identity_id`, 0.4–2.1 s cold), and the last contact reads every message's `sent_at` and `deleted_at`
(`SEARCH messages USING INDEX messages_by_sender_identity_id`, 1.8–6.6 s cold on the slow disk). Sync triggers clear kinds, so a store searched read-only right after a
sync takes the same path until a writable people list runs (an interpretation from the code).

The people lane has no time limit: only the messages and mail statement carries `wc_time_limit`. That is why it could
run 11 s while messages stopped at 2 s.

### 3. Lanes run one after another

[`for (const resource of only)`](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/services/search-all.ts#L549)
awaits each lane before the next. `node:sqlite` runs each statement synchronously on the one connection, so the
lanes cannot overlap in this process. The numbers agree: the whole search reads less than the sum of its lanes
(38 MB against about 98 MB summed at P3), because lanes share pages, and it takes about as long as its lanes' cold
reads. Running lanes in parallel would need several connections in worker threads, and with one disk queue it would
gain less than reading fewer pages.

### Not causes

- **P1's 10 title trigram tables** (`2cf0e199b`): 36.3 MB against 37.5 MB before; notes went from 7.2 to 6.1 MB.
- **P4a, P4b parts 1 and 2, the meetings PR:** within 0.3 MB of the commit before.
- **P3's read-only open:** every commit here was measured on a read-only open, and the baseline's slow cell was a
  read-only open too (198 ms in search-all-quick). Each lane P3 kept read the same bytes as at `ee73f1623` (messages
  12.6, mail 27.3 → 28.6, notes 6.1 → 6.2 MB), and the P3 bench store as written, with 1,000 rows waiting, read
  37.6 MB against 38.0 MB drained. Lane times doubled at P3 in session 1 only because P3 was measured last, on the slow
  disk; the session 2 pair shows the same lane times for both.

## Fixes, ranked by gain

| # | fix | where | measured gain | trade-off |
| --- | --- | --- | --- | --- |
| 1 | Give 3-letter quick queries the newest-rows window, as 1–2 letters have: `<` becomes `<=` | [search-all.ts:414](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/services/search-all.ts#L414) | quick, cold: messages lane 12.6 → 1.8 MB, mail 28.4 → 7.2 MB | quick finds a 3-letter start only in the newest 2,000 messages and 2,000 mail |
| 2 | A covering index `messages (sender_identity_id, outgoing, chat_id)` | a store migration | people lane 37.3 → 1.3 MB, 0.8 s → 16 ms cold, when kinds are stored | +1.2 MB of index on this store (183.9 → 185.2 MB) |
| 3 | Work out people kinds in upkeep (a writable close, `store migrate`), so a read-only search finds them current | [people-list.ts:750](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/store/sqlite/people-list.ts#L750), the upkeep | with fix 2: 44.9 → 1.3 MB (inferred: the two measured states) | upkeep takes longer after a sync that adds people |
| 4 | For the default mode: cut the word-start candidates in the word index before rows are read | lucene.ts, the `d` and `f` CTEs | not measured; up to the 12.6 and 28.6 MB of fix 1 | a larger change to the main search statement |
| 5 | The mail lane also runs the messages statement with no messenger account in scope | [messages-search.ts:540](https://github.com/WireCatLabs/cli-core/blob/977a0e1d735dd98b861132e88b24546499dcf173/src/services/messages-search.ts#L540) | 25% fewer read calls, the same bytes | small |

With fixes 1 and 2 applied in a local `dist/` and on a copy of the drained store, with the time limit lifted so no
search stops early, quick start3 (50) read 15.5 / 19.3 MB p50 / p95 cold, against 36.8 / 58.6 MB on the same store
without them ([no-limit-977a0e1d-with-both-fixes.md](results/no-limit-977a0e1d-with-both-fixes.md),
[no-limit-977a0e1d-drained.md](results/no-limit-977a0e1d-drained.md)): about 2.4 times fewer bytes. They took 176 /
223 ms against 926 / 1,436 ms, but the run without the fixes started on the slow disk (2.1 ms per read) and the run
with them ended on a calm one (0.13 ms), so the bytes are the fair comparison. The default mode stays at 37.7 MB until
fix 4.

What fix 1 changes in the answers, warm, for the 50 queries ([kinds.ts](kinds.ts)): messages 141 → 135 hits, mail
153 → 155, notes 153 → 155, issues 103 → 105, the other kinds the same. Each query still fills its page of 20 here,
because every 3-letter start has thousands of matches in this store. On a real store a rare name whose messages are
all older than the newest 2,000 would no longer be found by quick. Whether that is acceptable is a product decision.

Without a migration, fix 2 has a second form: `search all` needs only a person's name and contact, so the people lane
could skip the ties and kinds work. Not measured.

## What was not measured

- **The owner's store** (5.3 GB, 118k mail threads). Candidate counts and the people tie's reads grow with rows, so
  the cost is likely larger (a hypothesis).
- **The default mode with a fix for word starts** (fix 4), fix 3 itself, and fix 2 without a migration.
- **The disk's slow state**: why random reads went from 127 µs to 2 ms. Times in this page are from one machine in
  one afternoon; bytes read are the stable figure.
- **wcat and `commands --serve`** cold: only cli-core's `searchAll` was measured. Node, wcat and cli-core code stayed
  in the cache.
- Meaning (no model), whole words, 1–2 letter queries in default mode, and a store with rows waiting in the queues
  apart from the one as-is run.
