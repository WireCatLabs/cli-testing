# Local embedding speed: threads, sessions, batches and the load on the machine

## Why

A benchmark pilot built a wcat store from a slice of a Telegram archive (2026-12-07). Embedding took 97% of the
build: conversation chunks (about 500 characters) at 4.4 vectors a second and messages (about 120 characters) at 8-9,
EmbeddingGemma 300M on the CPU, load average 25-40 on 24 cores. Scaled to a 1M-message archive (about 1.14M vectors)
that is 29-45 hours, about a day and a half. The owner asked for embedding several times faster for every user, with
no change to the vectors, so stores embedded before stay valid.

cli-core embedded one text per ONNX Runtime call on 8 threads, and its callers handed the model 8 texts at a time.
Questions:

1. Which of thread count, more sessions, thread spinning and batched inputs makes it faster on this laptop?
2. Which of them keeps every vector within cosine 0.9999 of today's?
3. How much does the load on the machine explain?

Decision fed: what cli-core ships ([cli-core#3841](https://github.com/WireCatLabs/cli-core/pull/3841), merged), and
whether the GPU is worth its own work. After the owner chose the GPU (2026-12-08), a fourth question: is the GPU's
GGUF file at least as close to the full model as today's file, and does search find as many records with it? That
fed whether cli-core ships it.

## Setup

- Laptop: AMD Ryzen AI 9 HX 370 (24 threads), Radeon 890M, 59 GB RAM, Linux. Shared with other sessions: the load
  average moved from 6 to 54 during the runs and is given beside every number (1-minute load before and after).
- Node 24.19.0, ONNX Runtime 1.30.0 native (Microsoft's Linux x64 CPU build, as cli-core downloads it).
- EmbeddingGemma `onnx-community/embeddinggemma-300m-ONNX` at `5090578`, `onnx/model_q4.onnx`, as cli-core pins it;
  e5-small for the second model check.
- cli-core main at `350d855` and the branch of the PR below, each built (`pnpm build`).
- Data: two synthetic sets from the round-3 benchmark corpus (written from scratch, English, no real data),
  `make-sets.mjs`: `short`, 60-250 characters, mean 100 (31-32 tokens, like a message), and `long`, cut at about 500
  characters (mean 497, 116 tokens, like a conversation chunk). 300 texts each in the first runs, 1,024 later.
- Every run with the network off (`bwrap --unshare-net`) and `DBUS_SESSION_BUS_ADDRESS=disabled:`.
- Cosine: each variant's vectors against the same set's baseline run, one text per call (`cosine.mjs`).

Commands, from this folder (`<dist>` is a built cli-core `dist`):

```sh
node make-sets.mjs <corpus.jsonl> sets 1024
sh grid.sh <dist> out 'threads=8 label=base' 'threads=4' 'threads=8 batch=16 bucket=exact pool=256' ...
sh e2e.sh <main dist> <branch dist> e2e    # cli-core's own embedder, main against the branch
sh followup.sh <main dist> <branch dist>   # e5-small, and one run under strace
sh recheck.sh <branch dist>                # e5-small with the `batches` flag, embed-speed.mjs under strace
sh gpu.sh <node-llama-cpp dir> <embeddinggemma-300M-Q8_0.gguf> gpu   # llama.cpp on Vulkan and on the CPU
node cosine.mjs out                        # 384 as a second argument for e5-small
```

`embed-speed.mjs` opens the session itself through cli-core's loader, so it can vary threads, sessions, spinning
(`session.intra_op.allow_spinning`) and batches. `e2e.mjs` calls cli-core's own `openLocalEmbedder` the way sync does:
slices of 128 texts in store order.

## Results (2026-12-07)

### Threads, sessions and spinning (one text a call, identical vectors)

Vectors/s; load is the 1-minute average before → after the run.

| Variant | long | load | short | load |
| --- | --- | --- | --- | --- |
| 8 threads (today) | 17.8 | 6.5 → 7.8 | 25.0 | 25.3 → 25.3 |
| 4 threads | 12.1 | 7.8 → 7.8 | 25.2 | 25.2 → 25.2 |
| 12 threads | 18.7 | 7.8 → 9.3 | 16.7 | 25.2 → 26.1 |
| 16 threads | 18.1 | 9.0 → 11.5 | 8.5 | 26.1 → 30.6 |
| 24 threads | 6.4 | 11.5 → 21.4 | 5.1 | 31.9 → 36.6 |
| 8 threads, no spinning | 14.1 | 21.4 → 19.1 | 31.6 | 34.8 → 33.1 |
| 2 sessions × 8 threads | 15.3 | 18.0 → 17.5 | 20.5 | 31.8 → 31.2 |
| 3 sessions × 8 threads | 11.3 | 17.5 → 20.3 | 14.0 | 31.2 → 31.4 |
| 3 sessions × 6 threads, no spinning | 8.8 | 20.3 → 21.0 | 26.9 | 30.1 → 28.6 |
| 4 sessions × 4 threads, no spinning | 6.9 | 19.8 → 20.4 | 28.7 | 27.6 → 24.9 |
| 8 threads again, end of the pass | 9.2 | 23.6 → 25.7 | 48.7 | 23.3 → 22.3 |

Every one of these gave the baseline's vectors exactly (lowest cosine 1.000000). An interleaved pair at load 11-22
put no spinning below spinning: long 12.8 and 13.9 against 13.1 and 15.6, short 40.4 and 41.6 against 49.0 and 54.3.

### Batches

| Variant (8 threads) | long | lowest cosine | short | lowest cosine |
| --- | --- | --- | --- | --- |
| padded, sorted, 8 a call | 11.1 (load 20-23) | 0.999996 | 63.3 (load 24-25) | **0.999777** |
| padded, sorted, 16 a call | 10.8 (load 22-24) | 0.999996 | 65.8 (load 23-24) | **0.999624** |
| one token count a call, up to 16 | 14.6, 18.1 (load 17-22) | 0.999996 | 66.1, 70.4 (load 11-13) | 0.999997 |
| one text a call, same pass | 13.1, 15.6 (load 17-22) | 1 | 49.0, 54.3 (load 11-14) | 1 |

Padding moves short texts' vectors below the 0.9999 bar, as CORE-22 found in November. Rows of one token count need
no padding and stay at 0.99999. The pass above sorted all 300 texts at once; sync hands the model a slice at a time,
so the gain depends on how many texts of a slice share a token count (1,024 texts, `pool` = texts per `embed()` call,
up to 32 a call):

| Texts per call | Texts per ONNX run, long | long | Texts per ONNX run, short | short | lowest cosine |
| --- | --- | --- | --- | --- | --- |
| one a call (today) | 1 | 13.0, 12.4 (load 6-23) | 1 | 54.0, 54.2 (load 11-17) | 1 |
| 8 (today's slice) | 1.12 | 12.4 (load 17-23) | 1.15 | 54.8 (load 14-16) | 1 |
| 64 | 2.21 | 12.6 (load 22) | 2.42 | 64.5 (load 13-14) | 0.999995 |
| 256 | 5.92 | 14.1, 17.0 (load 17-22) | 6.24 | 72.5, 73.7 (load 11-12) | 0.999994 |
| 1,024 | 14.84 | 14.3 (load 19-20) | 14.42 | 77.0 (load 12) | 0.999992 |

### cli-core main against the branch, end to end

`openLocalEmbedder` from each build, 1,024 texts in slices of 128, interleaved. The machine was at load 42-54, the
pilot's conditions.

| Build | short | load | long | load |
| --- | --- | --- | --- | --- |
| main | 4.55, 4.45 | 42 → 49, 44 → 54 | 1.81, 1.74 | 50 → 48, 46 → 52 |
| branch | 7.71, 7.15 | 51 → 45, 54 → 50 | 2.84 | 47 → 46 |

The branch's vectors against main's: lowest cosine 0.999994 (short), 1.000000 (long). The second long branch run
was stopped by the 40-minute limit of the shared run queue.

### e5-small: same-length rows still drift

The same comparison with e5-small (`model_quantized.onnx`, 8-bit), load 48-55: short 47.0 → 49.0, long 12.1 → 14.0
vectors a second, but the lowest cosine against main was **0.9928** (short) and **0.9927** (long), means 0.997 and
0.998. Its file is full of `DynamicQuantizeLinear` nodes, which by the ONNX definition take one scale over the whole
input tensor, so another text in the call moves a vector even with no padding. EmbeddingGemma's 4-bit file has none
(its weights are in `MatMulNBits`) and does not drift. cli-core
therefore batches only models marked as measured (`batches: true`, EmbeddingGemma alone); e5-small runs one text a
call as before. Rerun on the branch with that flag (`recheck.sh`, load 38-45): e5-small's lowest cosine against main
1.000000 on both sets, 41.6 and 12.9 vectors a second.

### The GPU through llama.cpp, as qmd runs it (2026-12-08)

qmd embeds with the same model on this laptop's Radeon 890M: node-llama-cpp 3.22.3 with its prebuilt Vulkan build
and `ggml-org/embeddinggemma-300M-GGUF` (`Q8_0`), from the benchmark's qmd 2.9.0 install. `gpu-llama.mjs` runs that
library and file directly, with the passage prefix cli-core uses, one text a call (`gpu.sh`). Same 1,024-text sets,
network off.

| Runtime | short | load | long | load |
| --- | --- | --- | --- | --- |
| llama.cpp, Vulkan (Radeon 890M) | 44.0 | 51 → 51 | 37.9 | 37 → 31 |
| llama.cpp, Vulkan, 4 contexts at once | 41.7 | 51 → 51 | 38.4 | 30 → 29 |
| llama.cpp, CPU, 6 threads | 5.0 | 51 → 40 | 9.6 | 29 → 23 |
| cli-core main, ONNX on 8 CPU threads (above) | 4.5 | 42-54 | 1.8 | 46-52 |
| cli-core with this change (above) | 7.4 | 45-54 | 2.8 | 46-47 |

| Vectors compared | short lowest / mean cosine | long lowest / mean cosine |
| --- | --- | --- |
| Vulkan against cli-core's ONNX vectors | 0.9403 / 0.970 | 0.9446 / 0.960 |
| llama.cpp CPU against cli-core's ONNX vectors | 0.9412 / 0.970 | 0.9451 / 0.960 |
| Vulkan against llama.cpp CPU (same GGUF) | 0.9995 / 0.99976 | 0.9996 / 0.99976 |

The GPU runs 6-10x faster than cli-core on the CPU at the same load, and the load barely moves it (44-51 a second at
load 25-51). Its vectors are not cli-core's: the GGUF file gives different vectors on the CPU too, so the gap is the
model file, not the GPU. A store embedded this way needs its own vector key, and every existing store re-embeds once.
Which of the two files is closer to the full-precision model was not measured. One Vulkan run under strace made no
`connect`, `sendto` or `sendmsg` call.

### Which file is closer to the full model, and does search change? (2026-12-08)

Before cli-core moves to the GGUF file, two checks the owner's lead asked for, local and small, scripts in
[quality/](quality/) (`prepare.mjs` makes the sets, `run.sh` embeds them, `analyse.mjs` compares):

- **Closeness.** 1,000 synthetic passages from the round-3 memory corpus (500 of 60-250 characters, 500 cut at about
  500) and the 45 dev questions that have key records, embedded with the full-precision EmbeddingGemma
  (`onnx-community/embeddinggemma-300m-ONNX` `onnx/model.onnx`, fp32, same commit as cli-core's), with cli-core's
  4-bit file, and with the 8-bit GGUF on Vulkan. Cosine of each to the full model's vector of the same text.
- **Search.** A slice of the corpus: every dev key record found in it (85 of 86; one is missing for all files alike)
  and 2,000 other records, cut into 3,136 chunks of 1,200 characters. Each question ranks records by its best chunk;
  counted are questions with any key record in the top 10, with all of them, key records found of all, and a key
  record first. No agent, no judge.

| Against the full model | passages lowest / 5th percentile / mean | questions lowest / mean |
| --- | --- | --- |
| cli-core's ONNX 4-bit (`model_q4.onnx`) | 0.9418 / 0.9554 / 0.9658 | 0.9620 / 0.9722 |
| GGUF 8-bit (`Q8_0`), Vulkan | 0.9993 / 0.9997 / 0.99975 | 0.9997 / 0.99978 |

| 45 dev questions, 85 key records | any key in top 10 | all keys in top 10 | key records in top 10 | key first |
| --- | --- | --- | --- | --- |
| ONNX 4-bit | 40 | 26 | 0.688 | 26 |
| GGUF 8-bit, Vulkan | 41 | 27 | 0.699 | 27 |
| Full precision (fp32) | 39 | 25 | 0.688 | 28 |

The GGUF file is far closer to the full model than the 4-bit ONNX file, and finds as many key records: the
differences are one or two questions of 45, which is noise at this size. The 4-bit file's 0.94-0.97 is the
quantization, not the runtime. Speed in the same runs, 6 CPU threads at load 9-38: chunks 40 a second on Vulkan,
8.1 with the 4-bit file and 9.7 with the full model; short passages 57, 20 and 22. On the CPU the full model is no
slower than the 4-bit file, but it is a 1.2 GB download.

### cli-core's GGUF path

cli-core added the model as `embeddinggemma-gpu`
([cli-core#3842](https://github.com/WireCatLabs/cli-core/pull/3842); opt-in, its own vector key), with node-llama-cpp installed as an
engine on first use and no install script run. `quality/e2e-gguf.mjs` runs cli-core's built embedder in a throwaway
`WIRECAT_STATE_DIR`: the engine installed (about 90 MB on Linux x64, no CUDA), and 50 passages gave vectors equal to
the direct llama.cpp run above (lowest cosine 1.000000) at 73-75 a second. With Vulkan hidden
(`VK_ICD_FILENAMES` pointing nowhere), node-llama-cpp fell back to its CPU build: 26.9 a second, lowest cosine 0.9997
to the Vulkan vectors. Under `strace -f -e trace=connect,openat`: no `connect`; the only files written outside the
state folder were the Mesa driver's shader caches in `~/.cache`.

### Old vectors with the new query model, and other systems (2026-12-08)

The owner asked to make the GGUF file the default if it works on other systems, and whether stores must be embedded
again at once. Two checks answered that.

**Mixed spaces.** The same slice and 45 questions as above, with questions embedded by one file and chunks by the
other, and a store where half the chunks (every other one) have each file's vectors. `quality/analyse.mjs` prints
these rows.

| Chunks | Questions | any key in top 10 | all keys in top 10 | key records in top 10 | key first |
| --- | --- | --- | --- | --- | --- |
| ONNX 4-bit | ONNX 4-bit | 40 | 26 | 0.688 | 26 |
| GGUF 8-bit | GGUF 8-bit | 41 | 27 | 0.699 | 27 |
| ONNX 4-bit | GGUF 8-bit | 40 | 26 | 0.699 | 25 |
| GGUF 8-bit | ONNX 4-bit | 40 | 25 | 0.688 | 27 |
| half and half | GGUF 8-bit | 40 | 26 | 0.688 | 26 |
| half and half | ONNX 4-bit | 40 | 27 | 0.699 | 26 |

A question embedded with either file finds as many key records among the other file's vectors: every row is within
one or two questions of 45. So old vectors keep working with the new query model on this set. cli-core still waits
until every text has a new vector before it switches, because 45 questions cannot show a small loss.

**Other systems.** cli-core's workflow `gguf.yml`
([cli-core#3846](https://github.com/WireCatLabs/cli-core/pull/3846), scripts `check-gguf.ts` and `compare-gguf.ts`)
downloads `embeddinggemma-gpu` through cli-core on GitHub's runners, embeds six texts in English, Russian and Spanish,
and compares the vectors to Linux x64. The runners have no GPU, so this is llama.cpp's CPU build everywhere but the
Mac, where Metal ran.

| System | llama.cpp download | unpacked | model file | lowest cosine to Linux x64 | Node | Bun |
| --- | --- | --- | --- | --- | --- | --- |
| Linux x64 | 88.6 MB | 195.4 MB | 333.6 MB | 1.0 | passed | passed |
| Linux arm64 | 47.4 MB | 71.6 MB | 333.6 MB | 0.999731 | passed | passed |
| macOS arm64 (Metal) | 45.7 MB | 70.0 MB | 333.6 MB | 0.999702 | passed | passed |
| Windows x64 | 80.4 MB | 172.2 MB | 333.6 MB | 0.999725 | passed | passed |

Linux x64 downloads more because node-llama-cpp's arm64 and armv7l packages list x64 among their CPUs, so the
engine install takes them too. Every run printed download progress (126-129 lines). The Intel Mac runner was dropped:
pnpm could not install itself there from the lockfile, so that system is not checked.

### Network and telemetry

Two runs under `strace -f -e trace=connect,sendto,sendmsg,socket,openat` inside the network-less jail, each with
1,024 short texts on EmbeddingGemma: cli-core's own embedder on the branch (`followup.sh`), and `embed-speed.mjs`,
which opens its sessions itself (`recheck.sh`). Neither made a `connect`, `sendto` or `sendmsg` call or opened a file
under `~/.cache/Microsoft/DeveloperTools/.onnxruntime/`, and that folder's files did not change during either run.
Both load the runtime through cli-core, which sets `ORT_DISABLE_TELEMETRY=1` before the binding loads; see
[the telemetry check](../onnx-telemetry/README.md).

The folder's database did change on this laptop at 23:27-23:30 and at 01:08, when no traced run was going. Other
sessions were running ONNX Runtime at those times (Python 1.32 in benchmark virtual environments among them). They
were not traced, so which program wrote it is not verified.

A direct check on 2026-12-08 with Python `onnxruntime` 1.32.0 from a benchmark virtual environment, one
`InferenceSession` on a tiny model under `strace -f -e trace=openat,connect`:

| How telemetry was switched off | opened `onnxruntime.db` and its journal |
| --- | --- |
| not at all | yes (5 opens, created for writing) |
| `onnxruntime.disable_telemetry_events()` before the session | yes, the same |
| `ORT_DISABLE_TELEMETRY=1` in the environment | no |

So Python ONNX Runtime writes that database by default, and the Python call does not stop it; only the environment
variable does. No `connect` happened in any of the three. A benchmark script that relies on the call keeps writing
there.

## What it showed

- **The load explains most of the pilot's 4.4 a second.** The same embedder ran 17.8 long texts a second at load 6.5
  and 1.8 at load 50: about ten times. Short texts: 54 at load 11, 4.5 at load 45-54. The 29-45 hour estimate is for
  a laptop running several other heavy jobs. A quiet one is probably several times faster with no change, but no run
  here had a load below 6.
- **More threads or more sessions do not help on a busy machine and hurt badly past the free cores.** 24 threads was
  about 3x slower than 8. Spinning off did not help in the interleaved pair.
- **Batching helps only without padding.** Texts of one token count in one call: about 1.2-1.4x at 64-256 texts a
  call and load 11-22, and 1.6-1.7x end to end at 128 a call and load 45-54 (fewer calls, each probably waiting less
  for threads the other jobs hold), with vectors within 0.99999.
- **The slice size matters.** Sync handed the model 8 texts at a time, and 8 texts rarely share a token count (1.12
  per run). At 128-256 per slice, 2.4-6 texts share a run.
- **Not every model can batch.** e5-small's 8-bit file drifts to 0.9927 even with same-length rows.
- **What shipped:** for EmbeddingGemma, cli-core runs texts of one token count together and hands the model 128 texts
  a call for conversations and message vectors (8 in the MCP server, whose shared model also answers searches). Not
  several times on the CPU: 1.2-1.7x depending on the load. One call of 128 long chunks takes about 45 s at load 50,
  so a sync can pass its deadline by up to one call.
- **The GPU is the several-times path, and no GPU path keeps today's vectors.** llama.cpp on Vulkan runs today with
  no build step (prebuilt binaries in node-llama-cpp), 6-10x cli-core's CPU speed, but with a GGUF file whose vectors
  differ (lowest cosine 0.94). cli-core's plan (`docs/dev/plans/2026-12-06-gpu-embedding.md` on its branch
  `feat/batched-passage-embedding`) measured Microsoft's WebGPU plugin with the same ONNX file at 18.2 passages a
  second, lowest cosine 0.9969, and it needs a native binding cli-core would build itself. Either way the stores
  re-embed or the bar changes: that is the owner's decision.
- **The GGUF file is the better copy of the model, not a worse one.** Against the full-precision model it scores
  0.9997 where cli-core's 4-bit ONNX file scores 0.966, and search finds as many key records. The owner chose the GPU
  path; cli-core ships it as an opt-in model with its own vectors, so no store mixes the two.
- **It works on Linux, macOS arm64 and Windows, and old vectors stay usable.** The vectors match across systems
  within 0.9997, and questions embedded with one file find as many records among the other's vectors. cli-core makes
  it the default and moves each store a part per sync, reading the old vectors until every text has a new one
  ([cli-core#3846](https://github.com/WireCatLabs/cli-core/pull/3846)).

## Not measured

- Russian text: the sets are English. Russian takes more tokens per character, so the token counts and how often they
  repeat differ.
- A quiet machine: no run had a load average below 6, and most were at 11-54.
- A whole sync or rebuild with a built CLI: the end-to-end runs call cli-core's embedder directly.
- Memory per run with 32 rows a call (capped at 8,192 tokens a call in cli-core).
- Speed on other systems, WebAssembly, and GPU batches (llama.cpp ran one text a call).
- Search quality of the batching change: the vectors are the same within 0.99999, so it was not rerun.
- Search quality beyond 45 dev questions on one slice: a difference of a few questions would need a larger set, and
  the full corpus with an agent was not run.
- The GGUF path on a real GPU other than this laptop's Radeon: the CI runners have none but the Mac's, so Windows and
  Linux arm64 ran on the CPU. NVIDIA GPUs were not tried (no CUDA build is installed; Vulkan covers them). Intel Macs
  were not checked.
