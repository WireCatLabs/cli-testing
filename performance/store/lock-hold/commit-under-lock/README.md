# Does a COMMIT keep other processes from the write lock while it syncs the WAL

Part of the bounded write lock work in cli-core ([lock-hold](../README.md), 2026-12-07).

## Why it was run

On the owner's machine the `wcat-import` timer logged every write that held the store's write lock for 1 s or more
(`WIRECAT_LOCK_SLOW_MS=1000`, wcat 3.10.41, cli-core 3.16.1, 2026-12-06 17:30 to 24:00, a 5.5 GB store with a 64 MB
WAL on a disk 98% full). Most long holds were not long bodies. Saving one page of message vectors held the lock up to
7.8 s, and 7.8 s of that was the commit, with a body of 5 to 100 ms. A save of record vectors held 7.4 s, also in the
commit. Writes with a 1 ms body (`maskStoredBotTokens`, `takeNewEvents`) spent 2.4 and 3.0 s in the commit. Twelve
vector saves gave up after their 5 s wait with "database is locked".

The question: is that commit time spent under the lock, and does `synchronous = NORMAL` take it out? With
`synchronous = FULL` SQLite syncs the WAL after each commit. With `NORMAL` it syncs only at checkpoints
([pragma synchronous](https://www.sqlite.org/pragma.html#pragma_synchronous),
[WAL performance](https://www.sqlite.org/wal.html)). An automatic checkpoint also runs inside the `COMMIT` call, but
after the lock is released, so a long commit in the log may or may not have kept anyone waiting. The answer fed the
decision to commit rebuildable writes (vectors, chunks, sweeps, backfills) with `NORMAL` in cli-core.

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe disk, Linux 7.0, Node 24.19.0 (`node:sqlite`).
- Data: synthetic rows only, a new SQLite file in a new folder, deleted after each run.
- [`run.ts`](run.ts): process A commits 400 transactions of 100 rows of 1,500 bytes, 20 ms apart. Process B tries
  `BEGIN IMMEDIATE` every millisecond with no busy wait and records when it got the lock. "probe longest wait" is the
  longest gap between two of its successes. Variants: `SYNCHRONOUS=FULL|NORMAL`, `AUTOCHECKPOINT=1000` (SQLite's
  default) or `0` (explicit passive checkpoints, timed apart), `DISK_WRITER=1` (a third process writes and syncs 1 MB
  blocks on the same disk, as other programs on the owner's machine do).

```sh
SYNCHRONOUS=FULL AUTOCHECKPOINT=0 DISK_WRITER=1 node run.ts <folder on the disk to measure>
```

## Results

Three runs on the same machine, all with the competing disk writer. Commit and wait in ms.

| run | disk | synchronous | autocheckpoint | commit p50 | commit max | probe longest wait |
|---|---|---|---|---|---|---|
| 1, busy disk | not recorded | FULL | 1000 | 11.1 | 298 | 301 |
| 1 | | FULL | 0 | 11.6 | **2,658** | **4,403** |
| 1 | | NORMAL | 1000 | 0.2 | 477 | 45 |
| 1 | | NORMAL | 0 | 0.2 | 121 | 123 |
| 2, `/home`, 90% full | NVMe | FULL | 1000 | 1.2 | 10 | 6 |
| 2 | | FULL | 0 | 1.2 | 17 | 18 |
| 2 | | NORMAL | 1000 | 0.1 | 385 | 52 |
| 2 | | NORMAL | 0 | 0.1 | 539 | 541 |
| 3, `/`, 96% full | NVMe | FULL | 1000 | 1.2 | 33 | 35 |
| 3 | | FULL | 0 | 1.3 | 45 | 46 |
| 3 | | NORMAL | 1000 | 0.1 | 854 | 856 |
| 3 | | NORMAL | 0 | 0.1 | 18 | 20 |

Raw lines, with the runs without a disk writer: [`run1-busy-disk.jsonl`](run1-busy-disk.jsonl),
[`run2-home-disk.jsonl`](run2-home-disk.jsonl), [`run3-root-disk.jsonl`](run3-root-disk.jsonl).

## What it showed

- When the disk was slow to sync (run 1), a FULL commit held the lock up to 2.7 s and the other process waited 4.4 s,
  close to the 5 s it waits before it fails. With NORMAL the same load kept it out at most 123 ms. That matches the
  owner's log: long commits with tiny bodies, and other writers failing their wait.
- When the disk synced quickly (runs 2 and 3), FULL cost a few ms per commit and the difference was gone.
- NORMAL does not remove every long commit. Writing the WAL pages can itself stall when another process floods the
  disk: up to 0.5 to 0.9 s in runs 2 and 3, under the lock. NORMAL takes out the sync, not the write.
- The median commit is about 10 times shorter with NORMAL in every run.

So the sync under the lock is real and costs seconds only when the disk is slow, which is what the owner's nearly full
disk was. cli-core commits with NORMAL only writes whose rows the next run computes again. A crash of the program loses
nothing either way. A power loss may roll back the last unsynced commits, never corrupt the file (the SQLite pages
above), and the next embed or sweep redoes them.

## Not measured

- The owner's real disk and store: run 1's folder was not recorded, and the slow-disk condition did not come back in
  runs 2 and 3, so the size of the gain there is the owner's next log, not this page.
- A power loss itself.
- Writes larger than 100 rows per commit.

## Follow-up: does the automatic checkpoint hold the lock (2026-12-09)

### Why it was run

The owner's next log (`WIRECAT_LOCK_SLOW_MS=1000`, cli-core 3.16.4 to 3.18.1, 2026-12-07 to 12-09) still showed saves
of message vectors with a body of a few ms and a commit part of 1 to 11.4 s, although those saves already commit with
`NORMAL`. One reading was that SQLite's automatic checkpoint runs inside the `COMMIT` call while the write lock is still
held, so the fix would be to move checkpoints out of the lock. SQLite's documentation says the opposite: the WAL hook
that runs the checkpoint "is invoked by SQLite after the commit has taken place and the associated write-lock on the
database released" ([wal_hook](https://www.sqlite.org/c3ref/wal_hook.html)), and the automatic checkpoint is PASSIVE
([wal_autocheckpoint](https://www.sqlite.org/c3ref/wal_autocheckpoint.html)). This run checks that on a real file.

### Setup

- Same machine, Node 24.19.0 (`node:sqlite`, SQLite 3.53.3), the root NVMe disk (86% full). Synthetic rows only.
- [`checkpoint.mjs`](checkpoint.mjs): process A writes a 400 MB WAL with the automatic checkpoint off
  (100,747 frames), then sets `wal_autocheckpoint = 1000` and commits one tiny row with `NORMAL`, so that one `COMMIT`
  call runs a checkpoint of the whole WAL. Process B writes a tiny row (`BEGIN IMMEDIATE`, `INSERT`, `COMMIT`) every
  millisecond with no busy wait, with `NORMAL` or `FULL`, and records each success.

```sh
PROBE_SYNC=NORMAL WAL_MB=400 node checkpoint.mjs <folder on the disk to measure>
```

### Results

Raw lines: [`checkpoint-results.jsonl`](checkpoint-results.jsonl).

| B commits with | A's `COMMIT` with the checkpoint | frames copied | B's writes during it | B's longest gap | B's slowest write |
|---|---|---|---|---|---|
| NORMAL | 284 ms | 101,200 | 261 | 4.8 ms | 0.6 ms |
| FULL | 239 ms | 100,966 | 145 | 40.9 ms | 85.6 ms |

### What it showed

- The automatic checkpoint does not keep another process from the write lock. B committed hundreds of writes while A's
  `COMMIT` call was still copying the WAL.
- It does load the disk: with `FULL`, B's own sync took up to 86 ms while the checkpoint wrote.
- So a long commit part of a `NORMAL` save in the log is mostly the checkpoint, after the lock. cli-core now prints that
  part apart (`checkpoint after the lock N ms`) so the log stops counting it as a hold. The writes that do hold the lock
  in their commit are `FULL` ones, through the sync measured above.

### Not measured

- The owner's disk, and a checkpoint that competes with other programs' writes there.
- Bun, and SQLite versions before 3.51.0.
