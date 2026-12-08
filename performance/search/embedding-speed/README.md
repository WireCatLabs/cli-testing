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
whether the GPU is worth its own work.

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

## Not measured

- Russian text: the sets are English. Russian takes more tokens per character, so the token counts and how often they
  repeat differ.
- A quiet machine: no run had a load average below 6, and most were at 11-54.
- A whole sync or rebuild with a built CLI: the end-to-end runs call cli-core's embedder directly.
- Memory per run with 32 rows a call (capped at 8,192 tokens a call in cli-core).
- Other systems (macOS, Windows, WebAssembly), and GPU batches (llama.cpp ran one text a call).
- Which file, ONNX 4-bit or GGUF 8-bit, is closer to the full-precision model, and search quality on GGUF vectors.
- Search quality: the vectors are the same within 0.99999, so it was not rerun.
