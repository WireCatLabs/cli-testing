# How long a large tracker sync holds the store's write lock

## Why it was run

The owner's scheduled `wcat sync` (the `wcat-import` timer, every 5 minutes) failed twice in a row while a long
`gthb <profile> sync` (12.5 minutes) wrote to the same `wirecat.db`. Each run failed one step with
`command.crashed`, "this is a bug (Error: database is locked)": the step waited the store's whole `busy_timeout`
(5 s) for the write lock. The unit exited 1 and systemd raised its failure alert
([cli-core#3742](https://github.com/WireCatLabs/cli-core/issues/3742)).

The issue suspected one write: the outermost `write` drains queued derived work (stems, mentions, involvements)
inside the lock, so a large batch might keep the lock for all of it.

The question: does a large tracker sync hold the write lock for long, and if so, in which part of the write? The
answer decides whether cli-core should split tracker batches or bound the drains, or whether the fix belongs on the
waiting side (a timer run that finds the store busy).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe, ext4, Linux 7.0, Node 24.19.0 (`node:sqlite`). Other agent
  sessions ran builds and test suites on the machine the whole time: load average 7 to 13 at the start of each run,
  and other programs wrote to the same disk. Each run's load and disk writes are in its JSON output.
- Code: cli-core `main` at `b1511e83d` (3.14.2) plus the lock timer of
  [cli-core#3744](https://github.com/WireCatLabs/cli-core/pull/3744), built with `pnpm build`.
- Data: synthetic only, in a new temp store each run. 8 repositories, 400 users with handles and addresses, 6,000
  issues and 24,000 comments. Every text names people with `@handle`, other issues by key, URLs and an address, so
  the mention and involvement queues fill as in a real sync.
- Writer: cli-core's own `syncTracker` over its `fakeTrackerSource`, pages of 100 (GitHub's `per_page`), with a 20 ms
  pause before each page in place of the network. The source is read one repository at a time, as gthb's is.
- The second process ([`contender.ts`](contender.ts)) does what the timer does meanwhile, once a second until the sync
  ends: `people.scanMatches()` (the step "people") and a note save through `notes.saveFileNote` (what the notes
  step writes). It counts each "database is locked" and the time of each step.
- Both processes run with `WIRECAT_LOCK_SLOW_MS=250`: cli-core prints each write that held the lock, or waited for
  it, at least 250 ms, split into body, drain, check and `COMMIT`, with the rows it drained and its caller.
- Two diagnostic variants change a pragma on every connection of both processes, for the bench only
  ([`pragmas.ts`](pragmas.ts)): `synchronous = NORMAL`, and `wal_autocheckpoint = 0`.

```sh
# From a cli-core checkout with dist built, or pass its path as the first argument
node performance/store/lock-hold/tracker-sync/run.ts /path/to/cli-core
LOCK_BENCH_SYNCHRONOUS=NORMAL node performance/store/lock-hold/tracker-sync/run.ts /path/to/cli-core
LOCK_BENCH_AUTOCHECKPOINT=0 node performance/store/lock-hold/tracker-sync/run.ts /path/to/cli-core
```

## Results

Each row is one run of the full sync (30,408 rows saved). "Longest hold" is the longest write of the sync, split as
total / body / `COMMIT`, in ms. The second process's times are per step, wait included.

| Run | Pragma | Load | Sync (s) | Holds ≥ 250 ms | ≥ 1 s | Longest hold | Refused | people p95 / max (ms) | notes max (ms) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | default | 8.0 | 380 | 10 | 0 | 803 / 16 / 787 | 0 | 28 / 1,264 | 1,253 |
| 2 | default | 10.9 | 191 | 7 | 2 | 1,178 / 14 / 1,165 | 0 | 44 / 718 | 1,271 |
| 3 | default | 13.2 | 360 | 7 | 0 | 487 / 17 / 471 | 0 | 24 / 1,917 | 579 |
| 4 | `synchronous = NORMAL` | 12.7 | 385 | 6 | 1 | 1,188 / 15 / 1,173 | 0 | 11 / 210 | 712 |
| 5 | `wal_autocheckpoint = 0` | 6.9 | 175 | 0 | 0 | under 250 | 0 | 29 / 275 | 164 |
| 6 | `wal_autocheckpoint = 0` | 8.7 | 352 | 1 | 0 | 866 / 1 / 865 | 0 | 20 / 363 | 1,221 |
| 7 | default | 7.5 | 348 | 3 | 0 | 522 / 10 / 512 | 0 | 27 / 844 | 562 |

A step's time is an upper bound on its wait: it also counts the step's own work and its own `COMMIT`. Run 7 also
printed each write that waited 250 ms or more for the lock. The longest wait was 522 ms in the second process and
519 ms in the sync.

Two earlier runs of the default, before the timer split the write into parts, had a longest write of 4,026 ms and
1,469 ms (body 13 ms, `COMMIT` 1,455 ms). In the first, the sync once waited 2,954 ms for the lock, and the second
process's slowest "people" step took 3,913 ms.

In every run, every write body took at most 35 ms, and the drains found nothing to do: tracker saves write
their own mentions inside the save, and the queues stayed empty. The long writes were `tracker.save`,
`sync.applyDelta`, and in the second process `scanMatches` and `saveFileNote`: all of them in `COMMIT`.

## What it showed

- **The synthetic tracker sync did not reproduce the failure.** The second process was refused 0 times in 9 runs,
  and no wait came near 5 s: the longest was about 3 s, in a run without the split.
- **Nothing in a tracker save holds the lock for long.** Bodies took at most 35 ms and drained 0 rows.
  Splitting batches or bounding the drains would not shorten any write measured here, so cli-core#3744 does neither.
- **The long parts are `COMMIT`, up to about 1.9 s on this loaded machine.** `COMMIT` also runs SQLite's automatic WAL
  checkpoint, and SQLite runs it after the write lock is released
  ([`sqlite3_wal_hook`](https://www.sqlite.org/c3ref/wal_hook.html)), so part of that time kept nobody waiting. With
  the automatic checkpoint off, one run had no write over 250 ms and the other one 866 ms `COMMIT` (with its fsync on a
  busy disk). This is consistent with the checkpoint, not proven: two runs, and the load differed between runs.
- **`synchronous = NORMAL` did not remove the long commits** (1.2 s at most), but the second process's median step
  fell from about 6 ms to about 1 ms. That is a data point for
  [cli-core#3382](https://github.com/WireCatLabs/cli-core/issues/3382), not a fix for this issue.
- **The fix is on the waiting side.** A timer run of `wcat sync` now defers a step that finds the store busy
  (`store.busy`) to the next run and exits 0
  ([wirecat#1047](https://github.com/WireCatLabs/wirecat/pull/1047),
  [files-cli#63](https://github.com/WireCatLabs/files-cli/pull/63)). Its contract test holds the write lock from another
  connection past the 5 s wait.

## Not measured

- gthb's code and documents sync, which a real `gthb sync` runs after the tracker kinds. The holder in the owner's
  failure may be there. The next step is a real `gthb <profile> sync` with `WIRECAT_LOCK_SLOW_MS=1000` next to the
  timer, once cli-core#3744 is released.
- The owner's store size and disk. A real store is gigabytes, so a checkpoint and the queries in a write may take
  longer than in a new temp store.
- The fake source's own cost dominates the 175 to 385 s each sync took and the 300 to 900 ms gaps between its
  commits. Neither reflects GitHub's latency.
- The 4,026 ms write of the first run was not split into parts.
- An idle machine.
