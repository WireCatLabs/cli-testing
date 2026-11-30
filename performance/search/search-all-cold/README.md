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

The fixes are in cli-core [#3513](https://github.com/WireCatLabs/cli-core/pull/3513): see
[After the fixes](#after-the-fixes).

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

After the fixes, with a built clone at one commit and its work folder:

```sh
node cold.ts measure --core /abs/cli-core-clone --dir /abs/work-folder/bench-<sha> --quick --no-limit
node cold.ts measure --core /abs/cli-core-clone --dir /abs/work-folder/bench-<sha> --quick --no-limit --upkeep-only
node statements.ts --core /abs/cli-core-clone --dir /abs/work-folder/bench-<sha> > statements.md
node hits.ts record --core /abs/cli-core-clone --dir /abs/work-folder/bench-<sha> --out /abs/hits-<sha>.json
node hits.ts diff /abs/hits-<before>.json /abs/hits-<after>.json
node index-build.ts /abs/copy-of-a-v81-store.db /abs/cli-core-clone/drizzle/<version-82 folder>/migration.sql
node warm.ts --core /abs/cli-core-clone --dir /abs/work-folder/bench-<sha> --lane messages --reps 15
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

## After the fixes

cli-core [#3513](https://github.com/WireCatLabs/cli-core/pull/3513) applies fixes 2, 3, 4 and 5 above, and goes
further than fix 4 asked: every statement that read a row per candidate now reads an index. Fix 1 was not applied.
The owner's question was: "is there no index? there must be one, and the speed must be normal". The answer is yes,
for messages, mail and people. Notes keep their reads because their order cannot come from an index (below).

What changed, as store version 82 (additive, `minCompatible` 79):

- `messages (sender_identity_id, outgoing, chat_id)` and `messages (chat_id, outgoing, sender_identity_id)` for the
  people ties (fix 2), replacing `messages_by_sender_identity_id`.
- `messages (sent_at)` and `emails (coalesce(sent_at, received_at))`. A word start's candidates are ranked from the
  word index, cut to the page plus every tie at its edge by a walk of the time index, and only then are rows read
  (fix 4).
- `messages_by_id_scope` and `emails_by_id_scope` start with the row key and hold the account, chat, sender and
  deleted columns. The candidates' scope and the total count are checked from them instead of the rows. SQLite never
  picks an index that starts with the rowid on its own, so the statements name it (`INDEXED BY`), and only when they
  read no other column.
- People kinds are stored by the upkeep, after a sync, in `serve` and in `store migrate` (fix 3), before mail types.
- The mail lane skips its messages pass when no mail is kept as messages (fix 5).

### Bytes and time per lane, cold and warm

Same store generator and method as above: the generator with one-to-one chats written as `dialog`, as cli-core
writes them (it wrote `private`, which made the people ties take another path), drained, with the time limit lifted.
p50, `ana mar inf val pay` per lane, the 50 word starts for `all`. Before is main `b2f4e723` (3.6.0), after is
`a779bc17`. The two ran back to back, on a busy machine (load 13 to 17; cold random 4 KiB reads took 152 and 163 µs).
Bytes are the stable figure.

| rows | cold MB, before → after | cold ms | warm ms |
| --- | --- | --- | --- |
| all, default, start3 (50) | 44.8 → 20.2 | 1,499 → 652 | 224 → 179 |
| all, `--exact`, start3 (50) | 11.5 → 2.9 | 376 → 128 | 51 → 39 |
| all, quick, start3 (50) | 43.4 → 19.1 | 1,230 → 614 | 131 → 145 |
| messages | 12.5 → 5.0 | 389 → 202 | 42 → 79 |
| mail | 28.3 → 9.1 | 866 → 337 | 91 → 57 |
| people | 38.0 → 1.4 | 1,547 → 53 | 617 → 18 |
| notes | 6.2 → 6.4 | 141 → 125 | 35 → 32 |
| events | 3.0 → 2.7 | 69 → 73 | 22 → 20 |
| meetings | 3.5 → 3.3 | 130 → 108 | 53 → 49 |
| tracker | 1.7 → 1.7 | 47 → 56 | 16 → 14 |
| crm | 1.0 → 0.8 | 30 → 38 | 16 → 21 |
| business, tags, projects, organizations, memories, posts | 0.7 → 0.7 | 18–26 → 22–31 | 8–10 → 8–11 |

Raw: [before](results/after-fixes-ab-before-b2f4e723.md), [after](results/after-fixes-ab-a779bc17.md). Each lane's
statements, with the bytes, time and plan of the heaviest: [before](results/after-fixes-statements-before-b2f4e723.md),
[after](results/after-fixes-statements-a779bc17.md) ([statements.ts](statements.ts)). With people kinds cleared as
after a sync, and only the upkeep run (no writable search), no person was left without a kind, and the people lane
read 1.4 MB, down from 45.2 MB ([upkeep only](results/after-fixes-8feb8ed3-upkeep-only.md)).

The messages lane is slower warm (42 → 79 ms in this run, 43 → 49 and 43 → 54 in two calmer runs). Ranking the
candidates in scope runs the query's word tests a second time, over 3,154 index entries. This cost is small next to
the cold gain, and it is the next thing to cut. Correction, from [the follow-ups](#follow-ups-cli-core-3519): the word
tests were about 1.4 ms of it. Most of it was the `DENSE_RANK` window over every candidate.

### Plans, the statement that read most, cold `ana`

| lane | before | after |
| --- | --- | --- |
| messages | `SEARCH m USING INTEGER PRIMARY KEY (rowid=?)` for each of 3,154 candidates: 14.7 MB | order: `SEARCH m USING COVERING INDEX messages_by_id_scope (id=? AND account_id=?)`, 3.4 MB; page: rowid for the cut only |
| mail | the same for `emails`, plus a messages pass over mail accounts: two statements of about 15 MB | `SEARCH emails USING COVERING INDEX emails_by_id_scope (id=?)`, no messages pass |
| total count (both) | rowid for each candidate: 11 MB for messages | `COVERING INDEX messages_by_id_scope` / `emails_by_id_scope` |
| people | `SEARCH s USING INDEX messages_by_sender_identity_id`, `SEARCH o USING INDEX messages_by_time` | `USING COVERING INDEX messages_by_sender_identity_id_outgoing_chat_id`, `messages_by_chat_id_outgoing_sender_identity_id` |
| notes | `SEARCH n USING INTEGER PRIMARY KEY`, ordered by a computed `at` (the newest file's time, front matter): 3.8 MB | unchanged |
| events, meetings, tracker, crm | rowid for each candidate, 0.3 to 1.8 MB a statement | unchanged |

Notes and the small lanes were left as they are. A note's time is worked out per row from its files and front
matter, so no index holds the order. Every other lane reads under 3.5 MB, and 0.7 MB of that is opening the store,
as the trivial lanes show.

### The same hits

[hits.ts](hits.ts) records every answer of the messages and mail lanes, through `searchAll` and through
`searchStore`: the 50 word starts and 7 other queries (whole words, two words, an OR, a phrase, a NOT, a date and a
field), in default, `--exact` and quick mode. It keeps the hits in order with their refs, scores, exact flags, the
total and `hasMore`. Before (`dd05da02`, without the cut) against after (`a779bc17`): 684 answers, 8,456 hits each,
0 differ ([diff](results/after-fixes-hits-diff.txt)). The 9 errors on both sides are the invalid date and the mail
field the queries carry on purpose.

### The cost of the upgrade

Opening a version 81 store builds the six indexes once. With #3513 alone, a read-only open migrated a store one
version behind, so the build could be the user's first search after the upgrade, unless `store migrate` or `serve`
ran first. Since [#3519](#follow-ups-cli-core-3519) a read-only open reads a version 81 store as it is, and only a
writable open builds them. On the drained bench
store (175 MB) it took 2.3 s cold, read the messages table four times and the mail table twice, and added 5.8 MB
(3.3%) ([index-build.ts](index-build.ts), [result](results/after-fixes-v82-index-build.md)). On the owner's 5.3 GB
store the reads grow with the messages and mail tables, so the build likely takes tens of seconds (a hypothesis, not
measured).

## Follow-ups (cli-core #3519)

### Why we ran it

Three things in #3513 needed a fix before Desktop's Ctrl+K relies on it. A read-only open migrated an older store, so
the first search after the upgrade built the indexes and wrote to the store, and a search must never write (#3506).
A lane that hit its 2 s time limit failed the whole `search all`. And the messages lane was slower warm. The
questions: does a read-only search of a version 81 store find the same hits without writing, do the cold bytes stay,
and how much of the warm regression goes away. The answers decided whether #3519 merges.

### What changed

- Version 82 is marked as one a read-only open may skip: it only creates and drops indexes. A version 81 store is
  read as it is; a version 79 or 80 store is migrated to 81 only, since every search reads 81's title tables. The
  statements that name a v82 index with `INDEXED BY` fall back when it is missing.
- `search all` skips a lane that runs out of time and names it in `skipped` (`code: "timeout"`).
- The cut places the candidates by their order keys sorted in SQL, without the `DENSE_RANK` window.

### Setup

Same bench store and method as [After the fixes](#after-the-fixes), measured 2026-11-30 07:10–07:35 on the same
machine. Builds: before #3513 `b2f4e723`, main `6a4375b4`, the #3519 branch `994758df` (the cold runs used its
working tree before the commit, so their header names `6a4375b43`). The version 81 store is the drained store of
`b2f4e723`, copied. Commands: `cold.ts measure --quick --no-limit`, `hits.ts record` and `diff`, and
[warm.ts](warm.ts) (new: one lane warm, 15 runs per query, builds run in turns).

### Results

| | main `6a4375b4` | #3519 |
| --- | --- | --- |
| cold MB p50: all default / `--exact` / quick | 20.2 / 2.9 / 19.1 | 20.2 / 2.9 / 19.1 |
| cold MB p50: messages / mail / people | 5.0 / 9.1 / 1.4 | 5.0 / 9.1 / 1.4 |
| warm, messages lane, sum of 5 medians, load 4–9 | 159 ms | 134 ms (before #3513: 107) |
| warm, messages lane, sum of 5 medians, load 22 | 246 ms | 181 ms (before #3513: 169) |

Raw: [cold, main](results/followups-cold-main-6a4375b4.md), [cold, #3519](results/followups-cold-994758df.md),
[warm A/B](results/followups-warm-ab.md). In the calm run, #3519 removes about half of what #3513 added: 52 → 27 ms
over the 5 queries. The rest, about 5 ms a query, is the cut's own page statement and its walk of the time index, not
the word tests. The mail lane is faster warm than before #3513 in both runs.

**The same hits.** `hits.ts`, main against #3519 on the v82 store: 684 answers, 8,456 hits, 0 differ
([diff](results/followups-hits-diff.txt)). Main on v82 against #3519 on the version 81 copy read as it is: 0 differ
([diff](results/followups-hits-diff-v81-read-as-is.txt)). The copy kept its sha256 and stayed at version 81.

**A version 81 store read as it is**, cold: all 50.2 MB p50, messages 15.6, mail 19.7, people 38.0 MB
([result](results/followups-cold-v81-read-as-is-994758df.md)). That is the cost before #3513, and it lasts until a
writable open builds the indexes.

### What was not measured

- The time a large store waits for its index build in `serve`'s idle slice. The build runs in one writable open and
  holds the write lock for its whole length, not for a 50 ms slice.
- Warm times on a calm machine: both runs shared the machine with other jobs.

## Index build during serve

### Why we ran it

Desktop keeps a warm `wcat commands --serve` for Ctrl+K quick search. When no request comes for 1 s, the server
runs idle work: it opens the store writable and indexes what a sync wrote. After #3519 that writable open was the one
that built version 82's six indexes. A migration runs in one synchronous `node:sqlite` call on the thread that answers
requests, so we expected the first Ctrl+K after the upgrade to wait for the whole build, likely tens of seconds on the
owner's 5.3 GB store. That was a guess, not a measurement. The questions: how long the build takes, whether a
`search all --quick` sent to the server waits for it, and whether that wait goes away when the idle work leaves the
migration to `store migrate` or a sync. The answer decided the fix in cli-core
[#3522](https://github.com/WireCatLabs/cli-core/pull/3522), before the next release.

### The answer

- **The build is short on a fast disk.** About 0.7 s on a 647 MB store and 1.5 s on a 1.9 GB one, cold. That is a
  writable open of the version 81 file minus the same open of the version 82 file. Growing at that rate, the owner's
  5.3 GB store would take about 4 s (extrapolated, not measured). On the disk's slow moments
  ([The disk](#the-disk)) it would take several times longer.
- **A request sent to serve during the build waited for all of it.** On the 1.9 GB store, the first quick search
  answered after 2.8–2.9 s. On the built store it answered after 1.2–1.4 s. With a build started in another process at
  the same time, it took 2.8–3.7 s. When another process already holds the write lock, the idle work waits up to
  SQLite's 5 s busy timeout on the same thread, and the request waits with it (4.7 s in the cli-core test).
- **After the fix, the first answer came in 0.6–0.8 s**, and no later answer took over 0.8 s. That held while another
  process built the indexes: WAL lets the server's read-only connections read during that write.
- **The idle work blocks requests even on a store that is already at version 82.** One upkeep slice is meant to take
  50 ms, but the longest one took 0.9 s on the 647 MB store and 2.0 s on the 1.9 GB one. The writable open before it
  took 0.45–0.87 s cold. This is why the first answer on a built store (1.2–2.1 s) was slower than on a version 81
  store after the fix. #3522 does not change that.

### Setup

- Machine as in [Setup](#setup), the same day. cli-core `main` at `37a673765` (#3519) before, the same commit with
  #3522's change after.
- Stores: the bench generator `bench/search-all-quick/bench.ts`, cut off after the store is written as `cold.ts` does,
  at `--scale 4` (400,400 messages, 80,300 mail) and `--scale 12` (1,200,400 messages, 240,300 mail). It took 6 and
  18 minutes. `prepare` made a version 81 file from each: the six indexes dropped, the old sender index back, the
  version 82 row deleted, then `VACUUM INTO`. The version 82 file was vacuumed too, so both lie on the disk alike.
  Version 81: 647 and 1,909 MB.
- `build`: one writable `openStore` of a cold copy in a process of its own, then upkeep in 50 ms slices for 10 s, as
  the idle work runs it. Two runs each.
- `serve`: the command server test CLI of cli-core (`src/testing/command-server-cli.ts`, with the store as tg starts
  one), bundled from the clone's source, on a cold copy. The first `search all --quick` goes out 1.5 s after the server
  is ready (about 1.9 s by the server's clock). Then one every 250 ms, each after the answer before, for 12 s. The test
  CLI's provider is `chat`, so the bench's messenger account was renamed to it; the messages lane reads its 1.2 million
  messages. `--elsewhere` starts a writable open in another process 1.2 s after ready, as a sync would. Two runs each.
- Throwaway `HOME`, `XDG_*` and `CHAT_*` folders, `DBUS_SESSION_BUS_ADDRESS=disabled:`. Synthetic data only.

```sh
node serve-build.ts prepare --core /abs/cli-core-clone --store /abs/bench-store.db --dir /abs/work-dir
node serve-build.ts build --core /abs/cli-core-clone --dir /abs/work-dir [--v82]
node serve-build.ts serve --core /abs/cli-core-clone --dir /abs/work-dir [--v82] [--elsewhere] --seconds 12
```

### Results

Script: [serve-build.ts](serve-build.ts). Raw output: [results/serve-build.md](results/serve-build.md).

**Writable open, cold** (ms, two runs):

| store | version 82 file | version 81 file (with the build) | the build | longest upkeep slice |
| --- | --- | --- | --- | --- |
| 647 MB | 451, 472 | 1,151, 1,118 | about 670 | 858–908 |
| 1.9 GB | 865, 822 | 2,424, 2,306 | about 1,520 | 1,961–2,024 |

**Serve, 1.9 GB store, first quick search** (ms from send to answer, two runs; p50 of all answers in brackets):

| file the server starts on | before (main) | after (#3522) |
| --- | --- | --- |
| version 82, built | 1,386, 1,238 (372, 399) | 2,073, 1,254 (485, 429) |
| version 81, idle work builds it | 2,823, 2,893 (339, 358) | not built: 623, 673 (431, 412) |
| version 81, another process builds it | 3,709, 2,783 (408, 436) | 736, 803 (408, 435) |

Before, every version 81 run ended at version 82, built by the server itself. After, the server left the file at
version 81, and only the other process built it. The version 82 row has the same code path before and after; its
spread (1.2–2.1 s) is the idle work's open and upkeep slices, not the build.

**Test.** cli-core #3522 adds a test to `command-server.test.ts`. Another connection holds the write lock of a
version 81 store, and the test CLI's `commands --serve` gets `search all --quick` after its idle work started. On main
the answer took 4.7 s and the test fails; with the fix it answers at once and the file stays at version 81.

### What was not measured

- The owner's store. Its rows by kind are unknown, so the 4 s figure is an extrapolation from two synthetic stores.
- The disk's slow state. All runs here hit the fast state.
- wcat itself: the test CLI is tg-shaped, so its `search all` has no mail, people or tasks lanes.
- Writable requests sent to serve, such as Desktop's memory add. Such a request opens the store writable, so on a
  version 81 store it still runs the build on the server's thread. The fix covers only the idle work.
- The long upkeep slices: why one slice takes up to 2 s against its 50 ms budget.

## What was not measured

- **The owner's store** (5.3 GB, 118k mail threads). Candidate counts and the people tie's reads grow with rows, so
  the cost is likely larger (a hypothesis).
- Fix 2 without a migration, and fix 1 (the quick window), which was not applied.
- The fixes on the owner's store and on a store with rows waiting in the queues.
- **The disk's slow state**: why random reads went from 127 µs to 2 ms. Times in this page are from one machine in
  one afternoon; bytes read are the stable figure.
- **wcat and `commands --serve`** cold: only cli-core's `searchAll` was measured. Node, wcat and cli-core code stayed
  in the cache.
- Meaning (no model), whole words, 1–2 letter queries in default mode, and a store with rows waiting in the queues
  apart from the one as-is run.
