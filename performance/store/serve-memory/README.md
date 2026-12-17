# What `serve` keeps in memory, and the people pass that lifted it

## Why it was run

The owner's `tg serve` for one profile used 928 MB of resident memory after 6 hours. 862 MB of that was anonymous
memory. It runs on tg 0.149.11 and cli-core 3.22.8, over a store of about 9.9 GB holding years of 8 messenger
accounts, mail and notes. On the 2 GB test server, `tg test serve` with 47 chats and 354 messages used 226 MB at start
and 290 MB in use. The question was whether `serve`'s memory grows with the archive, with uptime (a leak), or with the
number of chats and people. If one cache or pass grows with the store and serve does not need it, bound it.

## Setup

- Linux x64, Node 24.19.0 (heap limit 4,288 MB on this 59 GB machine), cli-core at `ec5c0aee2` (main, 2026-12-17)
  and the fix branch `perf/serve-memory`.
- **The owner's running serve was observed read-only:** `/proc/<pid>/smaps_rollup` and `/proc/<pid>/smaps` every
  10 s for an hour, the systemd journal's memory peaks, and the metadata of the run records it writes
  (`runs/<date>/<id>/run.json`: command, duration, tables written). No debugger, no signal, no restart, and no build
  of this branch opened the owner's store. Only totals are given here.
- **Synthetic stores:** all in a temporary folder with a moved `HOME` and `DBUS_SESSION_BUS_ADDRESS=disabled:`.
  - [generate.mjs](generate.mjs) builds messages over chats in several accounts, mail and notes. The words are
    Russian and English pseudo-words: a Zipf core plus a long tail.
  - [people.mjs](people.mjs) adds people through `savePeople` and settles the people pass once.
  - [stale.mjs](stale.mjs) clears every person's kind, as a release with new kind rules does.
- **The serve harness:** [serve.mjs](serve.mjs) runs cli-core's real `serve` command with a stand-in messenger. The
  stand-in delivers one new message every N ms, and with `BENCH_CHATS` it lists chats and history for the catch-up on
  start. The harness samples `process.memoryUsage()` and `/proc/self/smaps_rollup` every 5 s. With `--alloc` it also
  records a sampling heap profile that counts freed objects.
- **The people pass alone:** [kinds.mjs](kinds.mjs) runs it and reports its time, the JS it allocated and the heap it
  kept. [top.mjs](top.mjs) lists a profile's heaviest functions.

```sh
D=<cli-core>/dist
node generate.mjs $D s100k.db 100000                     # messages only
node generate.mjs $D rich.db 300000 --chats 2000 --accounts 4 --senders 60000 --mail 50000 --notes 2000 --unindexed
cp s100k.db p100000.db && node people.mjs $D p100000.db 100000
BENCH_CHATS=500 node --expose-gc serve.mjs $D rich.db 270 500
cp p100000.db sv.db && node stale.mjs $D sv.db && node --expose-gc serve.mjs $D sv.db 180 1000
cp p100000.db c.db && KINDS_CHUNK=5000 node --expose-gc kinds.mjs $D c.db 10000000 1
```

## Results

### 1. The owner's serve (totals only)

| | |
| --- | --- |
| Resident memory, 1.2 to 2.1 h uptime | 703 to 915 MB, swinging by about 100 MB between 10 s samples |
| Anonymous memory | 642 to 853 MB |
| V8 heap pages: 2,344 mappings of exactly 256 KB, all resident | 600 MB |
| malloc `[heap]` (SQLite's page cache and other native memory) | 114 MB |
| Native libraries loaded | the keyring and `vec0` only (no ONNX runtime, no LanceDB) |
| CPU | 39 % of one core, averaged over an hour |
| Runs that never connected (journal) | peaked at 164 MB |
| One start (journal) | 580 MB within 10 s of starting |

The memory is the JS heap, not SQLite. It is not a leak: the previous process sat at the same level after 6 h, and
this one went down as well as up. It is the high-water mark of the work serve repeats.

That work, from the run records of this process since it started:

- **One store open and close per arriving message.** 5,079 `serve tasks` runs in 2.5 h: p50 99 ms, p95 538 ms,
  908 s in all. On the synthetic store of 300,000 messages the same runs took p50 26 ms.
- **The upkeep slice every 30 s.** 180 `serve stems` runs: p50 332 ms, p95 1,064 ms, max 6,694 ms.
- **The people pass runs most of the time.** Over two days, 1,787 of 2,309 upkeep slices wrote `persons`.

### 2. Synthetic serve: archive size alone does not move it

| Store | Peak RSS | Live heap after GC |
| --- | --- | --- |
| 10,000 messages | 257 MB | 50 MB |
| 100,000 messages | 258 MB | 51 MB |
| 300,000 messages, 4 accounts, 50,000 mail, 2,000 notes, catch-up over 272 chats (8,160 messages) | 338 MB | 54 MB |

All runs delivered 2 messages a second, so every message opened and closed the store, as on the owner's machine.
None of them grew with uptime.

### 3. The people pass, when every person is stale

This happens after a release changes the kind rules (`forgetKinds`) or after an import of many people. Before the
fix, a pass over more than 20,000 stale people read all of them at once. It read every fact of every person in one go.

Store: 131,185 people, 100,000 messages. [chunks-100k.jsonl](chunks-100k.jsonl) has the rows.

| People per read | Time | JS allocated | Heap kept at the end | Max RSS above base (138 MB) |
| --- | --- | --- | --- | --- |
| all (before) | 6.0 s | 1,547 MB | 340 MB | 422 MB |
| 20,000 | 8.2 s | 1,562 MB | 138 MB | 319 MB |
| 10,000 | 8.9 s | 1,561 MB | 136 MB | 257 MB |
| **5,000 (the fix)** | 11.3 s | 1,570 MB | 53 MB | 223 MB |
| 2,000 | 13.7 s | 1,578 MB | 52 MB | 183 MB |

At 26,394 people the whole pass kept 69 MB and raised max RSS by 165 MB. The peak grows in line with the number of
stale people.

### 4. Serve over that store, before and after

`serve.mjs` ran 180 s at one message a second ([serve-before.jsonl](serve-before.jsonl),
[serve-after.jsonl](serve-after.jsonl)).

| | Peak RSS | Peak anonymous | Peak heap used | Peak heap total |
| --- | --- | --- | --- | --- |
| Before | 560 MB | 506 MB | 378 MB | 459 MB |
| After (5,000 per read) | 338 MB | 284 MB | 171 MB | 250 MB |

Both runs settled every kind. Both gave the memory back to the system only about 100 s after the pass, once serve was
quiet. A serve that gets a message every second or two, as the owner's does, is never that quiet, so it keeps the high
mark.

## What it showed

- **No cache in serve grows with the archive or with uptime.** The statement cache is capped at 1,000 per connection,
  the stem cache at 200,000 words per open, and the dictionaries are loaded once. mtcute's caches have their own LRU
  bounds. The live heap stays at about 55 MB on every synthetic store.
- **SQLite's settings are not the cause.** `cache_size` and `mmap_size` are left at their defaults, and malloc is about
  114 MB of the owner's 900 MB.
- **What grows with the store is transient work.** With 4.3 GB of heap allowed, V8 lets the heap grow to several times
  the live size under a high allocation rate, and gives it back only when the process is quiet.
- **The largest single transient found is the people pass over many stale people:** about 2.6 KB kept and 12 KB
  allocated per person, all at once. It now reads 5,000 people at a time (cli-core `storeKinds`, `PASS_CHUNK`,
  [cli-core#3989](https://github.com/WireCatLabs/cli-core/pull/3989)), which cut serve's step from 367 MB to 145 MB above its start on 131,000 people. The pass takes about
  twice as long, which an upkeep in the background can afford.

## What was not measured

- **The owner's store shape:** the count of people, identities and organizations. Opening the store was out of scope.
  So it is not shown that a pass over many stale people is what lifted the owner's current process. Its 6.7 s slice
  at start wrote only 3 people, so that pass may instead have read without keeping (it lost the race with another
  writer). Or the incremental pass's store-wide reads may be what is slow there.
- **Organizations:** the synthetic stores had none, so the cost of `holdersOf` is unmeasured. Mail addresses at reserved
  test domains (`.example`) count as test data, so the scripts use other domains.
- **The cost of opening and closing the store per arriving message.** On the owner's store that is about 10 % of wall
  time and most of serve's CPU. It is not changed here.
- **mtcute's update catch-up on connect,** which only a real Telegram account exercises.
