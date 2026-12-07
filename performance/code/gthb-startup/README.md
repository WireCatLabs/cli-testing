# gthb's start: where a short command's time goes, and the first cuts

Run 2026-12-06 on gthb built from github-cli `main` (fd27008, cli-core 3.15.2-dev, cli-base 3.2.10) and from a
branch on top of it. The branch held two changes; [github-cli#57](https://github.com/WireCatLabs/github-cli/pull/57)
ships only the package one (see finding 2).

## Why it was run

The [summary commands page](../gthb-summaries/README.md) found that gthb's own start costs about 1.4 s a call: the
same one-request GraphQL query took 1.85 s in gthb and 0.48 s in `gh`, 1.1 s of it CPU time in gthb. Round 2 of the
usability pilot measured 494 ms and 198 MB for `--help` alone against 27 ms and 37 MB for `gh`
([cli-core#3734](https://github.com/WireCatLabs/cli-core/issues/3734)). The package was 20 MB, 2.4 times
linear-cli's ([github-cli#36](https://github.com/WireCatLabs/github-cli/issues/36)). An agent runs many short
commands and pays the start every time.

The questions: where does the time of a short command go, which part is gthb's and which is cli-core's, and what can
be cut without changing what any command answers?

The decision it feeds: which fixes go into gthb, cli-core and cli-base now, and what is left on cli-core#3734.

## Setup

- **Machine.** Linux, 59 GB RAM, Node 24.19.0, npm 11.17.0. Other sessions loaded the machine: the load average was
  20 to 28 during the A/B run and up to 50 during the profiles, so single numbers move by about 0.1 s.
- **Builds.** `before` is `pnpm build` of github-cli `main`; `after` the same plus the branch, which left the `api`
  group out of runs of gthb's own groups and shipped a smaller package. Both run as
  `node dist/bin/gthb.js` from one checkout, so both load the same cli-core and cli-base.
- **Offline scenarios** run on a throwaway profile `perf` in moved folders (`GTHB_CONFIG_DIR`, `GTHB_STATE_DIR`,
  `MESSAGING_STORE`, `WIRECAT_STATE_DIR` in a temporary directory) with the keyring out of reach
  (`DBUS_SESSION_BUS_ADDRESS=disabled:`). `api-call-offline` has no sign-in, so it stops where its first request
  would go.
- **Live scenarios** read GitHub with the owner's read-only profile: `api graphql 'query { viewer { login } }'` and
  `repos branches leemour/brazecli`. Nothing written. Only times are kept.
- **Method.** [scripts/measure.py](scripts/measure.py) runs every scenario with both builds in turn (before, after,
  before, …), 2 warm-up rounds, then 11 measured rounds, and keeps CPU time (user + system), wall time and peak
  memory from `/usr/bin/time`. CPU time is the headline: it moves less than wall time on a loaded machine. For
  offline commands it is larger than wall time because V8 compiles and collects garbage on other threads.

  ```sh
  python3 scripts/measure.py --build before=/abs/before/dist/bin/gthb.js --build after=/abs/after/dist/bin/gthb.js \
    --runs 11 --warmup 2 --live-profile <profile> --out data/runs.csv
  ```

- **Profiles.** `node --cpu-prof --cpu-prof-dir <dir> dist/bin/gthb.js perf --help`, and the same for
  `api repos get`, `api graphql` and `repos branches`, read with
  [scripts/profile-by-file.mjs](scripts/profile-by-file.mjs) `<file>.cpuprofile` (self time by file) and
  [scripts/profile-inclusive.mjs](scripts/profile-inclusive.mjs) `<file>.cpuprofile <function>` (time under each
  function whose name matches).
  The profile files are not kept here: they name local paths. Rerun them to check the table below.
- **Package.** `npm pack --dry-run --json --ignore-scripts` in the github-cli checkout.
- **Data.** [data/runs.csv](data/runs.csv), one row per run.

## Where the time goes

CPU profile of `gthb perf --help` on `main`, 714 ms in all:

| Part | ms | Whose |
| --- | --- | --- |
| cli-core's merged `index` chunk (9.9 MB): compiling it from the code cache | ~90 | cli-core |
| the same chunk's top-level code | ~240 | cli-core |
| of which psl's public suffix table | 27 | cli-core |
| of which checking the query examples' dates (`defineQuery`) | 20 | cli-base |
| of which the entity schemas and the Drizzle tables | ~40 | cli-core |
| building the program (`createProgram`) | ~110 | gthb and cli-core |
| of which the `api` group's 598 commands | 51 | gthb |
| of which cli-base's shared-contract snapshots and checks of every command | ~40 | cli-base |
| `node:http`'s ES module face, which loads undici | 19 to 27 | cli-core |
| garbage collection | 60 to 140 | all |

A live call adds the keyring read (35 to 46 ms) and, for an `api` operation, GitHub's 1.7 MB generated schemas
(79 ms to run, though a plain read checks nothing against them).

## Results

Median of 11 runs; CPU and wall time in seconds, peak memory in MB.

| Scenario | CPU before | CPU after | Wall before | Wall after | MB before | MB after |
| --- | --- | --- | --- | --- | --- | --- |
| `perf --help` | 1.05 | 0.95 | 0.81 | 0.72 | 198 | 197 |
| `perf doctor` | 0.92 | 0.87 | 0.69 | 0.69 | 204 | 203 |
| `commands --json` | 1.31 | 1.46 | 0.92 | 1.03 | 237 | 237 |
| `perf status --json` (offline) | 0.91 | **0.77** | 0.67 | **0.58** | 206 | **185** |
| `perf api repos get` (offline, stops at the token) | 1.45 | 1.43 | 0.96 | 0.97 | 291 | 291 |
| `api graphql` one query (live) | 1.08 | 1.12 | 1.18 | 1.23 | 234 | 233 |
| `repos branches` summary (live) | 1.18 | **1.04** | 1.42 | 1.42 | 231 | **214** |

| Package | before | after |
| --- | --- | --- |
| Unpacked | 20.3 MB | **9.0 MB** |
| Download (tarball) | 1.48 MB | **0.72 MB** |
| Files | 126 | 83 |

## What it showed

1. **Most of a short command is cli-core loading, not gthb working.** About 330 ms of the 714 ms `--help` is
   compiling and running cli-core's one 9.9 MB chunk, which holds the store, Drizzle, search, psl and every entity
   schema whether a command needs them or not. gthb's own code, apart from building its command tree, is a few
   milliseconds.
2. **Leaving the `api` group out of gthb's own commands saves about 0.14 s of CPU, but it did not ship.** With it,
   `status` and the `repos branches` summary were 0.14 s of CPU and 17 to 21 MB lighter. `--help`, `doctor`,
   `commands`, `api` and an MCP server still built the whole tree, so they did not change; their differences here (up
   to 0.15 s either way) are the machine's noise. A review found that cli-core checks a profile's permission keys
   against the built tree, so a profile with an `api.*` key (`api.list: deny`, gthb's own MCP example) refused every
   own-group command. Doing it right needs cli-core to know the `api` keys without building the commands; it is on
   cli-core#3734.
3. **The package is less than half its size.** It shipped all of `dist`; the bin runs only `dist/bin` and
   `dist/bundle`. The 11 MB of unbundled files and generated API description are never loaded. `dist/program.js`
   (6 KB) still ships: `upgrade` finds the installed package from its path.
4. **Three shared fixes are merged but not in these builds**, since gthb takes cli-core and cli-base at the next bump:
   - [cli-core#3789](https://github.com/WireCatLabs/cli-core/pull/3789): an `api` call loads the generated schemas
     only when a flag or the body is checked against one: about 80 ms of every plain `api` read.
   - [cli-core#3790](https://github.com/WireCatLabs/cli-core/pull/3790): `node:http` imported only where a server
     listens or a page is fetched: about 20 ms of every offline command.
   - [cli-base#835](https://github.com/WireCatLabs/cli-base/pull/835): one date formatter per time zone, so checking
     the query examples at start costs a few milliseconds instead of about 20.

   Their numbers come from the profiles above and from small benchmarks named in each pull request, not from this
   A/B run.

## After the shared fixes

Run 2026-12-06, later the same day, to check finding 4 on a built gthb before gthb 0.2.3.

- **Builds.** `before` is github-cli `main` at 9667d23 (cli-core 3.15.4, cli-base 3.2.10). `after` is the adoption
  branch of [github-cli#60](https://github.com/WireCatLabs/github-cli/pull/60): cli-core 3.15.6 (with #3789, #3790
  and the tracker changes of #3796) and cli-base 3.2.11 (with #835). Each runs from its own checkout, so each loads its
  own cli-core and cli-base.
- **Same machine and method** as above: two runs of [scripts/measure.py](scripts/measure.py), 2 warm-up rounds and 11
  measured each, load average 15 to 20. Data: [data/runs-adopt.csv](data/runs-adopt.csv),
  [data/runs-adopt-2.csv](data/runs-adopt-2.csv).

Median CPU and wall time in seconds, peak memory in MB; run 1 / run 2.

| Scenario | CPU before | CPU after | Wall before | Wall after | MB before | MB after |
| --- | --- | --- | --- | --- | --- | --- |
| `perf --help` | 0.61 / 0.63 | 0.56 / 0.59 | 0.49 / 0.53 | 0.43 / 0.53 | 199 | 192 |
| `perf doctor` | 0.65 / 0.65 | 0.58 / 0.67 | 0.49 / 0.60 | 0.44 / 0.53 | 203 | 198 |
| `commands --json` | 0.89 / 0.98 | 0.93 / 0.97 | 0.67 / 0.69 | 0.67 / 0.68 | 238 / 239 | 233 / 232 |
| `perf status --json` (offline) | 0.66 / 0.70 | 0.61 / 0.71 | 0.56 / 0.55 | 0.49 / 0.51 | 208 | 202 / 201 |
| `perf api repos get` (offline) | 0.97 / 1.04 | **0.73 / 0.72** | 0.68 / 0.77 | **0.59 / 0.59** | 291 / 290 | **216 / 215** |
| `api graphql` one query (live) | 0.81 / 0.82 | 0.89 / 0.89 | 1.05 / 1.07 | 1.17 / 1.05 | 235 | 236 / 223 |
| `repos branches` summary (live) | 0.73 / 0.76 | 0.79 / 0.85 | 1.23 / 1.23 | 1.26 / 1.52 | 232 | 232 / 231 |

What it showed:

1. **An `api` operation is a quarter cheaper.** 0.25 to 0.32 s of CPU and 75 MB less in both runs: cli-core#3789
   leaves GitHub's 1.7 MB generated schemas unloaded when nothing is checked against them. The profile above put it at
   about 80 ms of run time; the CPU saving is larger, as compiling and collecting that module ran on other threads too.
2. **Short offline commands are 5 to 7 MB lighter, and their time moved within the noise.** `--help` was 0.04 to 0.05 s
   faster in both runs; `doctor` and `status` were faster in one run and level in the other. #3790 and #835 each save
   about 20 ms, which this machine's load hides.
3. **The two live commands cost 0.06 to 0.09 s more CPU in both runs.** Their wall time is within the noise. The
   cause was a second full garbage collection; see [the api group built only when
   named](#the-api-group-built-only-when-named), finding 3.

## The api group built only when named

Run 2026-12-07, to check [cli-core#3815](https://github.com/WireCatLabs/cli-core/pull/3815) on a built gthb before
gthb adopts it. Finding 2 above could not ship in gthb alone; #3815 does it in cli-core's `run()`: a group mounted
with `lazyCommand` is built only when the typed words name it (help, `commands`, completion, MCP, the skill and the
guide still build everything), and a profile's `api.*` permission keys are checked against the group's declared
paths without building it. It also builds psl's public suffix table at the first lookup instead of at load.

- **Builds.** `before` is github-cli `main` at 5c3b65a on cli-core 3.16.1. `after` is the adoption branch
  ([github-cli#65](https://github.com/WireCatLabs/github-cli/pull/65)) on a local build of #3815 (cli-core 3.16.2
  plus #3815). Each runs from its own checkout.
- **Same machine and method** as above: [scripts/measure.py](scripts/measure.py), 2 warm-up rounds and 11 measured,
  load average 12 to 22. Data: [data/runs-lazy.csv](data/runs-lazy.csv).

Median CPU and wall time in seconds, peak memory in MB.

| Scenario | CPU before | CPU after | Wall before | Wall after | MB before | MB after |
| --- | --- | --- | --- | --- | --- | --- |
| `perf --help` | 0.75 | 0.68 | 0.55 | 0.50 | 193 | 186 |
| `perf doctor` | 0.69 | **0.54** | 0.51 | **0.42** | 198 | **178** |
| `commands --json` | 1.04 | 1.00 | 0.70 | 0.70 | 233 | 231 |
| `perf status --json` (offline) | 0.76 | **0.57** | 0.54 | **0.44** | 203 | **178** |
| `perf api repos get` (offline) | 0.79 | 0.76 | 0.56 | 0.57 | 216 | 210 |
| `api graphql` one query (live) | 0.97 | **0.86** | 1.06 | 1.01 | 237 | 232 |
| `repos branches` summary (live) | 0.89 | **0.71** | 1.26 | **1.17** | 233 | **213** |

What it showed:

1. **A command of gthb's own starts 0.15 to 0.19 s of CPU and 20 MB lighter.** `doctor`, `status` and the
   `repos branches` summary no longer build the 598 `api` commands. This is the 0.14 s finding 2 measured, now
   without the permission bug.
2. **`help`, `commands` and an `api` call change little, as designed.** They still build the whole group; what they
   gain is psl's table (0.03 to 0.07 s here, within this machine's noise).
3. **The live commands' extra CPU since cli-core 3.15.6 is gone.** It was garbage collection, not code: with
   `node --trace-gc`, `api graphql` and `repos branches` ran one full collection on 3.15.4 and two on 3.15.6 and
   3.16.1 (the second near the end, with about 49 MB live, marked on helper threads), so CPU rose while wall time
   did not. The main thread's CPU profile showed 3.15.6 spending 27 ms less in cli-core's code than 3.15.4. With
   #3815 both commands run one full collection again. The three-build run that showed it: 2026-12-07, median of 11,
   load 9 to 16, `api graphql` 0.83 / 0.89 / 0.92 s and `repos branches` 0.82 / 0.86 / 0.90 s of CPU on 3.15.4 /
   3.15.6 / 3.16.1, wall time and memory level ([data/runs-gc.csv](data/runs-gc.csv)).

## What was not measured

- A cold start (first run after install, empty compile cache), and a machine without other load.
- Splitting cli-core's `index` chunk, which is the biggest part left:
  [cli-core#3820](https://github.com/WireCatLabs/cli-core/issues/3820). Snapshotting shared commands lazily (about
  40 ms of `--help`): [cli-base#839](https://github.com/WireCatLabs/cli-base/issues/839).
- `gh` again: its numbers are on the [summary commands page](../gthb-summaries/README.md).
