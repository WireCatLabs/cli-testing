# ONNX Runtime telemetry: what a WireCat search wrote and tried to send, before and after the switch

## Why

The owner saw two new things on his computer after `wcat search`:
`~/.cache/Microsoft/DeveloperTools/.onnxruntime/onnxruntime.db` and a `deviceid` file beside it. WireCat is a
local-first privacy tool, and it sends no usage data by decision. The owner decided (NEED-174 A, 2026-11-29): find
out what ONNX Runtime writes and sends when WireCat runs a search, and turn it off.

WireCat runs its meaning models (e5-small, EmbeddingGemma, the reranker) through ONNX Runtime 1.30.0. After
`models download`, cli-core loads Microsoft's native library (`@wirecat/onnxruntime-<platform>`, built from
Microsoft's NuGet package) through the binding in `@wirecat/cli-core-onnx`. Before the download, and on systems
with no native build, the models run through WebAssembly.

The questions:

1. Does the native library write those files on its own, and does it try to reach Microsoft?
2. Does `ORT_DISABLE_TELEMETRY=1` stop it when JavaScript sets it before the binding loads, under Node and Bun?
3. Does the fix in cli-core ([cli-core#3483](https://github.com/WireCatLabs/cli-core/pull/3483)) stop it?

## What the source says

The source is ONNX Runtime at commit `4489503`. `microsoft/onnxruntime` answered 404 on 2026-11-29, so it was read
from the
[CodeLinaro fork](https://github.com/CodeLinaro/onnxruntime/tree/4489503269ea8f60fb536bf532189603936b5926). The
three files below did not change between that commit (2026-08-09) and the 1.30.0 release (2026-09-14). Their
strings (`deviceid.lock`, `Failed to persist telemetry device ID`, `ORT_DISABLE_TELEMETRY`) are in the shipped
libraries.

- `onnxruntime/core/platform/posix/telemetry.cc:437-560`. On Linux and macOS, when ONNX Runtime starts its
  environment, it creates Microsoft's 1DS telemetry client. The collector URL is
  `https://mobile.events.data.microsoft.com/OneCollector/1.0`, and the client keeps an event queue at
  `<cache>/onnxruntime.db`. It sends a hash of a persistent device id. It uploads "best effort", and events left in
  the queue go out on the next run.
- The same function returns early and writes nothing when `ORT_DISABLE_TELEMETRY` is `1`/`true`/`yes`/`on`/`y`,
  when `ORT_RUNNING_UNIT_TESTS` is truthy, or when one of 13 CI variables is set (`CI`, `GITHUB_ACTIONS`, …). The
  switches are in `core/platform/telemetry_environment.h:94-117`.
- `onnxruntime/core/platform/posix/device_id.cc:281-316`. The folder is `$XDG_CACHE_HOME` or `~/.cache` +
  `Microsoft/DeveloperTools/.onnxruntime`. On macOS it is `~/Library/Application Support/Microsoft/DeveloperTools/.onnxruntime`.
- `onnxruntime/core/platform/windows/telemetry.cc:259-273`. On Windows, telemetry is an ETW TraceLogging provider
  marked for Microsoft telemetry. Windows' own diagnostic data collects it, depending on the user's Windows
  settings. This build does not read `ORT_DISABLE_TELEMETRY`. It skips registering the provider only when
  `ORT_RUNNING_UNIT_TESTS` is truthy. In 1.30.0's `onnxruntime/core`, nothing else reads that variable.
- The Node binding creates the ONNX Runtime environment on the first session (`js/node/src/ort_singleton_data.cc`).
  It never calls the C API's `DisableTelemetryEvents`, and JavaScript cannot reach that call.
- Microsoft's [Privacy.md](https://github.com/microsoft/onnxruntime/blob/main/docs/Privacy.md), seen through
  context7 on 2026-11-29, describes the same switch: "Set `ORT_DISABLE_TELEMETRY=1` before ONNX Runtime
  initializes", and "the legacy Windows TraceLogging backend does not use this environment variable".

Strings in each library WireCat downloads:

| library | 1DS collector URL | `.onnxruntime` folder | `ORT_DISABLE_TELEMETRY` |
| --- | --- | --- | --- |
| `@wirecat/onnxruntime-linux-x64` 1.30.0 | yes | yes | yes |
| `@wirecat/onnxruntime-linux-arm64` 1.30.0 | yes | yes | yes |
| `@wirecat/onnxruntime-darwin-arm64` 1.30.0 | yes | yes (`Library/Application Support/`) | yes |
| `onnxruntime.dll` 1.30.0 (Windows x64, from `onnxruntime-node`) | no | no | no: `ONNXRuntimeTraceLoggingProvider`, `ORT_RUNNING_UNIT_TESTS` |

The WebAssembly build has no telemetry, per Privacy.md.

## Setup

- Linux x86_64, Ubuntu 26.04.1, kernel 7.0.0, Node 24.19.0, Bun 1.4.4, strace 6.19, gcc 15.2.
- `@wirecat/cli-core-onnx` 1.2.0 and `@wirecat/onnxruntime-linux-x64` 1.30.0 from npm. Both are checked against
  the sha256 that cli-core pins. These downloads happen before any probe runs, and are the only network traffic
  the script lets through.
- [probe.mjs](probe.mjs) opens the native binding and runs a one-node model (`y = x * [1, 2, 3]`, 99 bytes, from
  cli-core's `packages/onnx/test/multiply.onnx`). Then it stays alive for 45 s. No user data and no real model are
  involved.
- Each case runs the probe twice in a fresh `HOME`, so events queued by the first run can go out in the second. The
  environment is built from nothing: no CI variables, no `XDG_CACHE_HOME`, and `DBUS_SESSION_BUS_ADDRESS=disabled:`.
- **Nothing leaves the computer.** [net-guard.c](net-guard.c) is preloaded (`LD_PRELOAD`). It fails every
  connection and datagram except to a local proxy, and it also blocks the system resolver's sockets. All
  `*_proxy` variables point at that proxy. The proxy logs the host the client asks for (`CONNECT host:443`) and
  answers 403. No TLS handshake with Microsoft happened.
- `strace -f -e trace=openat,mkdir,mkdirat,execve,socket,connect` records file opens, started programs and sockets.
- Command, with the fix branch built (`pnpm exec tsc --build`):
  `node performance/search/onnx-telemetry/measure.mjs --wait 45 --cli-core /path/to/cli-core`

Cases:

| case | how ONNX Runtime is opened |
| --- | --- |
| `default` | as cli-core 3.3.0 opens it: nothing set |
| `env-var` | `ORT_DISABLE_TELEMETRY=1` in the environment the process starts with |
| `js-off-node` | `process.env.ORT_DISABLE_TELEMETRY = "1"` in JavaScript before the binding loads, Node |
| `js-off-bun` | the same under Bun |
| `cli-core-node` | through `onnxRuntime()` of the fix branch, Node |
| `cli-core-bun` | the same under Bun |

## Results (2026-11-29)

| case | files in the new `HOME` | `/etc/machine-id` read | internet sockets | asked the proxy for |
| --- | --- | --- | --- | --- |
| `default` | `.onnxruntime/deviceid` (36 B), `onnxruntime.db` (44 KB) | yes | 16 | `mobile.events.data.microsoft.com:443` × 8 |
| `env-var` | none | no | 0 | nothing |
| `js-off-node` | none | no | 0 | nothing |
| `js-off-bun` | `deviceid`, `onnxruntime.db` + `-wal` + `-shm` | yes | 14 | `mobile.events.data.microsoft.com:443` × 7 |
| `cli-core-node` | none | no | 0 | nothing |
| `cli-core-bun` | none | no | 0 | nothing |

The `.onnxruntime/` paths are under `.cache/Microsoft/DeveloperTools/`. Under Bun, Bun's own transpiler cache in
`~/.bun/install/cache` is left out. No case started another program (the libraries contain the string
`` echo `blkid; hostname` ``, but no run executed it), and the guard blocked nothing: every connection went to the
proxy. Trial runs that stayed alive 1 s and 3 s after the model showed no connection in `default`: the upload
comes later, so a short search can still leave events in the queue for the next one. Raw output: `results.json` and `strace-*.txt` in the work folder.

## What it showed

- **Yes, the library reports to Microsoft on its own.** A plain native session, with no network code of
  WireCat's, created the device id and the event queue, read `/etc/machine-id`, and connected to
  `mobile.events.data.microsoft.com` eight times within two 45-second runs. On a normal network these events reach
  Microsoft.
- **`ORT_DISABLE_TELEMETRY=1` stops all of it**, provided it is in the C environment before the binding loads: no
  folder, no machine-id read, no socket.
- **Setting `process.env` works under Node but not under Bun.** Bun keeps `process.env` writes inside JavaScript:
  in its `JSEnvironmentVariableMap.cpp` only the proxy variables reach the native environment, so the library never
  saw the switch. The cli-core fix also calls libc's `setenv` under Bun, through `bun:ffi`. That closed it.
- **The fix works on both runtimes**: `cli-core-node` and `cli-core-bun` wrote nothing and opened no socket, and
  the model still ran natively.

## Not measured

- **macOS and Windows at runtime.** On macOS the code and the switch are the same as on Linux (the strings above).
  The fix on Windows rests on reading the source. `ORT_RUNNING_UNIT_TESTS=1` keeps the ETW provider from
  registering. What Windows itself would have uploaded was not observed.
- **What the events contain.** The proxy refused before TLS, so no payload was seen. Per `telemetry.cc`, the events
  include the hashed device id, the ONNX Runtime version, session and process info, and the OS, CPU and memory.
  Custom model metadata is not uploaded.
- **An end-to-end `wcat search` with a real model.** The probe takes the same path, `onnxRuntime()`, without the
  100+ MB model download.
- **Other programs.** Any program with ONNX Runtime 1.29 or later writes the same folder, for example a desktop
  app that bundles `onnxruntime-node`. A folder that comes back on a machine is not proof that WireCat wrote it.
  `~/.cache/Microsoft/DeveloperTools/deviceid` (one level up) belongs to other Microsoft developer tools, not to
  ONNX Runtime.
