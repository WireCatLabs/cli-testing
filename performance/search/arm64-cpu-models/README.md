# Search models on a small arm64 board

## Question

Which text model should a small arm64 board use for search? The board has no GPU that the models can use, so every
model runs on the CPU. A good model finds the right records; a fast model indexes an archive in hours, not days. We
also asked: does indexing go faster on all 8 cores or on the 2 big ones?

Decision fed: NEED-74. The owner chose to keep embeddinggemma and to measure the 4-bit ONNX file's search quality
(2026-12-15). This page has that measurement.

## Hardware

- Board: Radxa Cubie A7A (radxa7a). 8 cores: 2 fast Cortex-A76 (CPUs 6 and 7, up to 2.0 GHz) and 6 slow
  Cortex-A55 (CPUs 0-5, up to 1.8 GHz), from `lscpu -e` and `/proc/cpuinfo`. 6 GB of memory (5.9 GB usable) and
  2 GB of swap. Linux, no GPU the models use.
- Node 24.24.0 and cli-core 3.22.0, the copy inside the published `@wirecat/wirecat` (its `dist` in `node_modules`),
  so each model runs exactly as `sync` opens it.
- One run at a time. Besides it, only a small import timer ran (about 5 s of CPU every 5.5 minutes). The 1-minute
  load average is in each `.out` line.
- Each run with `DBUS_SESSION_BUS_ADDRESS=disabled:`.

## Models compared

Every text model in cli-core's catalogue:

| Id | What it is | Vector size |
| --- | --- | --- |
| `e5-small` | multilingual-e5-small, ONNX | 384 |
| `e5-large` | multilingual-e5-large, ONNX | 1,024 |
| `embeddinggemma` | EmbeddingGemma 300M, the 4-bit ONNX file (`model_q4.onnx`) | 768 |
| `embeddinggemma-gpu` | EmbeddingGemma 300M, the GGUF file through node-llama-cpp; on this board it falls back to the CPU | 768 |

## Data, questions and key records

All data is synthetic: the round-3 benchmark corpus, written from scratch, English, no real data. The sets come from
[`../embedding-speed/quality/prepare.mjs`](../embedding-speed/quality/prepare.mjs):

- **Chunks:** every key record of the dev questions plus 2,000 other records picked at random (fixed seed), cut into
  pieces of up to 1,200 characters. That gives 3,136 chunks. Each model embeds all of them.
- **Questions:** the corpus's dev questions that have key records: 45 (the other 6 have none).
- **Key records:** for each question, the records the corpus's answer key lists as holding the answer. 93 in total.

## What each number counts

Each question is embedded, then every record gets the score of its best chunk, and records are ranked by that score
([`score.mjs`](score.mjs)).

- **any10:** questions (of 45) with at least one key record in the top 10.
- **all10:** questions (of 45) with every key record in the top 10.
- **keysIn10:** key records found in the top 10, of all 93.
- **first:** questions (of 45) where the first result is a key record.
- **chunks/s:** chunks embedded per second, 8 threads unless noted. Chunks are the slow part of indexing.
- **Peak memory:** the highest resident memory of the Node process during the run.

## Results

Quality from [`results-2026-12-14/scores.jsonl`](results-2026-12-14/scores.jsonl), all four scored in one run
(2026-12-17). Speed and memory from each run's `.out` line in the same folder.

| Model | any10 (of 45) | all10 (of 45) | keysIn10 (of 93) | first (of 45) | chunks/s, 8 threads | chunks/s, 2 A76 threads | Peak memory |
| --- | --- | --- | --- | --- | --- | --- | --- |
| e5-small | 33 | 18 | 0.559 (52) | 17 | 6.5 | 6.07 (first 512) | 0.8 GB |
| e5-large | 39 | 23 | 0.688 (64) | 18 | 0.85 | not run | 1.7 GB |
| embeddinggemma-gpu (GGUF) | **40** | **26** | **0.699 (65)** | **27** | 0.94 | 0.99 (first 256) | 1.1 GB |
| embeddinggemma (4-bit ONNX) | 39 | 25 | 0.677 (63) | 26 | 1.56 (first 512) | **2.32** (all; 2.72 on the first 512) | 0.8 GB |

Time to embed all 3,136 chunks: e5-small 8 min, embeddinggemma (ONNX, 2 threads) 23 min, embeddinggemma-gpu 55 min,
e5-large 62 min.

- The two embeddinggemma files find almost the same records: the 4-bit ONNX file misses one question more on
  every count and 2 of the 93 key records. On 45 questions that is one question, inside the noise.
- e5-small is 3-8 times faster than the rest but misses the most: 7 questions fewer than embeddinggemma-gpu with
  any key record in the top 10, and 10 fewer with the right record first.
- e5-large is as slow as the GGUF file, uses the most memory and puts the right record first far less often.

## 2 cores or 8

The board has 2 fast cores (Cortex-A76) and 6 slow ones (Cortex-A55). Speed checks on the first chunks only:

| Model | 8 threads | 2 threads on the A76 cores |
| --- | --- | --- |
| e5-small, 512 chunks | 6.32 chunks/s | 6.07 chunks/s |
| embeddinggemma-gpu, 256 chunks | 0.79 chunks/s | 0.99 chunks/s |
| embeddinggemma (ONNX), 512 chunks | 1.56 chunks/s | 2.72 chunks/s |

8 threads are at most 4% faster than the 2 fast cores (e5-small), and for the ONNX embeddinggemma they are 1.7 times
slower. Our reading (not measured on its own): the work is split evenly over the threads, so each step waits for the
slow cores. With 2 threads the board also keeps 6 cores free for everything else.

## Conclusion

- **Use the 4-bit ONNX embeddinggemma (`embeddinggemma`) on the board.** It finds the same records as the GGUF
  file within one question, embeds 2.5 times faster (23 min against 55 for this slice) and needs 0.8 GB instead of
  1.1. The GGUF file is meant for a GPU; this board has none it can use, so it runs on the CPU and is slower.
  Switching files changes the vectors, so a store built with one must be embedded again for the other.
- **Pin indexing to the 2 A76 cores with 2 threads** (`taskset -c 6,7`, 2 threads). It is faster for both gemma
  files (1.7 times for the ONNX one), within 4% for e5-small, and leaves the slow cores to the rest of the system.
- e5-small stays the fallback only if indexing time matters more than finding the right record.

Not measured: Russian text (the corpus is English); a real archive; search time for one question; e5-large on 2
threads; boards other than this one.

## Files

- [`bench.mjs`](bench.mjs): one model through cli-core's embedder: speed, peak memory, vectors to disk. An optional
  7th argument embeds only the first N chunks (a speed check; those vectors go to `*-firstN.f32`).
- [`score.mjs`](score.mjs): search quality from the saved vectors.
- [`run.sh`](run.sh): every model one after the other, then the scores.
- [`results-2026-12-14/`](results-2026-12-14/): each run's result line (`.out`), its progress log (`.log`), the
  queue log, and `scores.jsonl`. The runs are from 2026-12-14, except `gemma-onnx-full` and the scores
  (2026-12-17).
- [`results-2026-12-14/run-results/`](results-2026-12-14/run-results/): the full JSON each run wrote on the board
  (`<out dir>--<model>.json`: `full` for all chunks, `capped`, `threads-8` and `threads-a76` for the first chunks),
  copied before the board's work folder was deleted.
- [`results-2026-12-14/queue.sh`](results-2026-12-14/queue.sh): the board's queue, one run at a time, stopped under
  1 GB of free memory. Its input lines (`queue.txt`, `queue-gemma-onnx-full.txt`) are
  `<name> <cpus> <model> <out dir> <threads> [chunks limit]`.

Commands, on the board (`<dist>` is cli-core's `dist`, `<models>` its text models folder):

```sh
DBUS_SESSION_BUS_ADDRESS=disabled: taskset -c 6,7 node bench.mjs <dist> <models> embeddinggemma work/sets work/out 2
node score.mjs work/sets work/out e5-small e5-large embeddinggemma-gpu embeddinggemma
```
