# Finding the messages that need a vector

## Why it was run

A full build of a real Telegram archive (954,242 messages) ran `tg <profile> conversations rebuild` about 600 times.
Each run embeds at most 2,000 message passages, but it first read every message of the store, rendered its passage
(chat title, sender, day and text) and hashed it, to find the few without a current vector. The GPU was busy in about
21% of the samples; the rest was CPU work between the embedding batches.

The question: how much of a run is that scan, and how much is left when a run reads only the messages that need a
vector? It fed [WireCatLabs/cli-core#3886](https://github.com/WireCatLabs/cli-core/pull/3886) (the scan now asks SQLite for
messages with no vector or with edited text, and checks every message once a day).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 60 GB RAM, NVMe disk, Linux 7.0, Node 24.19.0. The machine was busy: load average
  37 to 43 on 24 threads, with a long build pinned to 6 cores. Absolute times are inflated; compare rows of one run.
- Code: cli-core `main` at 70e4fe8f3 plus the change. "Full check" is the code path `main` runs on every scan; it
  still runs once a day after the change.
- Data: synthetic, written by the script. 300,000 messages in 300 chats, one chat of 100,000 messages, 40 senders,
  short texts. Vectors are fake 4-dimension vectors saved under a test model name, so no model runs.
- Script: [`scan-bench.test.ts`](scan-bench.test.ts). Copy it into cli-core's `src/services/` and run:

  ```sh
  SCAN_BENCH=1 SCAN_N=300000 SCAN_LEFT=2000 SCAN_BUILD=1 pnpm exec vitest run src/services/scan-bench.test.ts --silent=false
  SCAN_BENCH=1 SCAN_N=300000 SCAN_LEFT=150000 pnpm exec vitest run src/services/scan-bench.test.ts --silent=false
  ```

  `SCAN_LEFT` is how many messages have no vector: 2,000 is a store after a sync, 150,000 is a store halfway through
  its first build (the case above).

## Results

One run each, wall time (CPU time close to it). The scan includes the sweep of gone messages, which takes 2.4 s here.

A store after a sync: 2,000 of 300,000 messages without a vector.

| Scan | Time | Messages in hand | Counted past the budget |
| --- | ---: | ---: | ---: |
| Full check (what `main` runs on every run) | 37.1 s | 2,000 | 0 |
| Incremental | 3.1 s | 2,000 | 0 |
| Incremental, again | 6.0 s | 2,000 | 0 |
| Incremental, after one new message | 4.0 s | 2,000 | 1 |
| Full check, a day later | 35.9 s | 2,000 | 0 |

A store halfway through its first build: 150,000 of 300,000 messages without a vector. This run came later, at load
average 9 to 11, so its times are lower than the table above for the same work.

| Scan | Time | Messages in hand | Counted past the budget |
| --- | ---: | ---: | ---: |
| Full check (what `main` runs on every run) | 11.4 s | 2,000 | 148,000 |
| Incremental | 0.83 s | 2,000 | 148,000 |
| Incremental, again | 0.84 s | 2,000 | 148,000 |
| Incremental, after one new message | 0.92 s | 2,000 | 148,001 |
| Full check, a day later | 9.5 s | 2,000 | 148,000 |

The gone-message sweep took 0.4 s of each scan in this run.

The conversation build of the 100,000-message chat, unchanged by this work: 66.4 s the first time, 125.7 s for a
rebuild with no new message. A chat's readiness for all 300 chats: 2.1 s.

## What it showed

- The full scan costs about 120 µs per message on this busy machine; reading only the messages that need a vector
  cuts a run's scan by about 10 times. What is left is one SQL pass with no rendering or hashing, plus the gone-message
  sweep.
- The conversation build of a large chat costs more than the scan: one new message in a 100,000-message chat makes
  a run spend about 2 minutes rebuilding it. This change does not touch that.

## What was not measured

- The real archive. 954,242 messages is about 3.2 times the synthetic store; the scan grows with the store, so the
  "full check" row would be about 2 minutes there on this machine, and the incremental row a few seconds. Not run.
- A whole `conversations rebuild` run, with the model and the GPU.
- The conversation build is measured only for one chat of 100,000 messages, as it is: it was not changed.
