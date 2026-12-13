# Warm models in wcat's long-running processes

## Why

The owner ruled on 2026-12-13 that models load when a search needs them and unload after about 10 idle minutes. A
check of wcat's MCP server found that it kept no model of its own: each `search all` call loaded the meaning model
again, and the reranker too where it runs. The tg and max MCP server already keeps each model in a child process and
closes it after 10 idle minutes.

The question: what does a call over wcat's MCP server (and over the command server Desktop keeps) cost before and
after these processes keep their models warm the same way? The answer fed cli-core
[#3949](https://github.com/WireCatLabs/cli-core/pull/3949), which adds `keepModelsWarm()`.

## Setup

- Linux x86-64, Node 24.19, 2026-12-13. wcat from `main` (cli-core 3.21.4) before, and the same wcat built against
  the cli-core branch after.
- A throwaway store: [data/](data/) holds 3 people and 20 messages written from scratch, imported with
  `wcat records import data --account import:synth` and embedded by `wcat sync`.
- Model: EmbeddingGemma 300M, 4-bit ONNX (`wcat models download embeddinggemma`), downloaded into the throwaway
  folder.
- Every run had `WIRECAT_STATE_DIR`, `WCAT_STATE_DIR`, the config folders and `XDG_CONFIG_HOME`, `XDG_DATA_HOME`,
  `XDG_STATE_HOME` and `XDG_CACHE_HOME` pointed at that folder, and `DBUS_SESSION_BUS_ADDRESS=disabled:`.
- [mcp-time.mjs](mcp-time.mjs) starts `wcat mcp serve`, sends four `search all` calls through `wcat_read`, lists
  the server's model child processes and times its exit:
  `node mcp-time.mjs <wcat bin> "broken lifting equipment" "money shortage this quarter" "new colleague starting" "who has the site keys"`.
- [serve-time.mjs](serve-time.mjs) does the same through `wcat commands --serve`, the command server Desktop runs.
- [idle-check.mjs](idle-check.mjs) loads cli-core's built `embed.js`, keeps models warm with a 2 s idle time, and
  shows the model's child process before and after the idle time: `node idle-check.mjs <cli-core>/dist`.
- `WIRECAT_EMBED_WORKER=0` turns off the warm embedding worker. Without it each process uses the model in a worker
  process of its own, shared through a socket in `XDG_RUNTIME_DIR`. macOS and Windows have no `XDG_RUNTIME_DIR`, so
  they never use that worker.

## Results

`search all` call time, two runs of four calls each:

| process | worker | before, each call | after, first call | after, later calls |
|---|---|---|---|---|
| wcat MCP server | off | 470–620 ms | 650–700 ms | 100–160 ms |
| wcat MCP server | on | 110–270 ms | 250–560 ms | 140–210 ms |
| wcat command server | off | 560–890 ms | 1,040 ms | 100–120 ms |
| wcat command server | on | 120–370 ms | not run | not run |

- After the change, the MCP and command servers each ran one model child process across all calls. It exited with
  the server, 70–90 ms after stdin ended.
- [idle-check.mjs](idle-check.mjs): call 1 took 693 ms and call 2 took 15 ms, both on child process 2786486. Three
  seconds later no child was left. Call 3 took 595 ms on a new child.
- The first call after the change with the worker on (556 and 530 ms) started a new worker: the branch build has its
  own version key.

## What it showed

- Where the warm embedding worker runs (Linux with `XDG_RUNTIME_DIR`), it already kept the query model warm for wcat's
  servers. Their calls cost the same before and after.
- Where it does not run, each call loaded the model again: 470–890 ms against 100–160 ms warm. That is macOS,
  Windows, or the worker turned off.
- The change keeps one copy in a child process and unloads it after the idle time, as the tg and max MCP server does.

## Not measured

- The reranker. On `main` wcat's `search all` does not rerank; that comes with cli-core's `feat/search-all-rerank`.
  The reranker goes through the same holder, and a unit test checks that it opens once across two calls.
- A real store, macOS and Windows, the GGUF model (`embeddinggemma-gpu`), and memory use.
