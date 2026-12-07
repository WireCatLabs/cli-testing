# How long the embed step's sweep of gone messages holds the write lock

Part of the bounded write lock work in cli-core ([lock-hold](../README.md), 2026-12-07). The commit side of the same
logs is in [commit-under-lock](../commit-under-lock/README.md).

## Why it was run

On the owner's machine the `wcat-import` timer logged every write that held the store's write lock for 1 s or more
(`WIRECAT_LOCK_SLOW_MS=1000`, wcat 3.10.41, cli-core 3.16.1, 2026-12-06 17:30 to 24:00, a 5.5 GB store). Each embed
run starts with `dropGoneMessages`, which drops the chunks and vectors of messages that were deleted or emptied. It held
the lock 12.7 to 13.8 s, all of it in the body: one `DELETE` that read every chunk of the account inside the write.
Another process waits 5 s for the lock and then fails with "database is locked".

The question: does reading the chunks in pages without the lock, then dropping the gone ones 500 per write with the
condition checked again under the lock, keep every write short, and how long does a second process wait meanwhile?
The answer fed cli-core's `dropGoneChunks` (`src/store/sqlite/gone-chunks.ts`), now used by every sweep of gone chunks.

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe disk (`/home`, 90% full), Linux 7.0, Node 24.19.0.
- Code: cli-core before, `43edb5c28` (3.16.1 plus one MCP change), and after, branch `fix/bounded-write-locks` at
  `f850e7cd1`. Both built with `pnpm build`.
- Data: synthetic only. One account, one chat, 300,001 messages with a chunk and a 4-dimension vector each, 1% of the
  messages marked deleted (3,000), copied from one seed row straight through SQL. 244 MB file, built in 21 to 40 s,
  deleted after each run.
- [`run.ts`](run.ts) opens the store through the build's own `openStore`, with `WIRECAT_LOCK_SLOW_MS=0` so every write
  prints its hold, and calls `vectors.dropGoneMessages`. A second process tries `BEGIN IMMEDIATE` every millisecond with
  no busy wait. Its longest gap between two successes is how long it was kept from the lock.

```sh
DBUS_SESSION_BUS_ADDRESS=disabled: node run.ts <cli-core checkout with dist> <folder on the disk to measure> 300000 10
```

## Results

Two runs each, ms. "Other writes" are the store's own upkeep on open (`refreshTerms`, `maskStoredBotTokens`).

| build | sweep writes | longest sweep hold | whole sweep | longest other write | second process's longest wait |
|---|---|---|---|---|---|
| before | 1 | 596 | 600 | 72 | 575 |
| before | 1 | 504 | 505 | 76 | 482 |
| after | 16 | 26 | 786 | 78 | 79 |
| after | 16 | 51 | 1,433 | 181 | 181 |

Raw lines: [`results.jsonl`](results.jsonl).

## What it showed

- Before, the whole sweep is one write: 0.5 to 0.6 s on 300,000 chunks, and the second process waits all of it. The
  owner's 13.8 s on a 5.5 GB store is the same write on a larger and colder file.
- After, each write drops at most 500 chunks and held the lock 26 to 51 ms, whatever the store's size. The second
  process waited at most 181 ms, and that was the store's own upkeep on open, not the sweep.
- The whole sweep takes longer (0.8 to 1.4 s), because it reads every chunk outside the lock and pauses between
  writes. Nothing waits for that time.
- cli-core's test `src/store/write-budget.test.ts` keeps it so: with 500 gone among 100,000 chunks it fails when one
  write of the sweep holds the lock for more than a third of the sweep's time. The old sweep failed it with one write
  of 134 to 140 ms out of about 140 ms. A share rather than a fixed time, so a slow CI runner does not fail it.

## Not measured

- The owner's store itself, or a cold page cache: the 13.8 s there was not reproduced at this size.
- Other gone-chunk sweeps (tracker, records, content, CRM activities, images), which share the same code.
- A share of gone messages other than 1%.
