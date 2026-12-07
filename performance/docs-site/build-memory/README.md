# Memory of the wirecat.dev build

Measured 2026-12-07 on [cli-docs](https://github.com/WireCatLabs/cli-docs) `main` at `e8467489` and on
[cli-docs #866](https://github.com/WireCatLabs/cli-docs/pull/866), which shipped the change.

## Why we ran it

The site's Deploy run hung in about 3 of 5 runs on 2026-12-07, at `next build`, until the job's time limit. One of
those runs was meant to publish a blog post. The runner has 16 GB of RAM, and the build needed more. A hung build
fails nothing: it stops the deploy and every page change behind it.

[cli-docs #864](https://github.com/WireCatLabs/cli-docs/pull/864) gave the build 16 GB of swap as a stopgap. The
question here: what in `next build` takes the memory, and can the build need less, so that it fits the runner
without leaning on swap? The answer decided what #866 changed.

## Setup

- **Machine.** AMD Ryzen AI 9 HX 370, 24 threads, 59 GB RAM, Linux. The build is pinned to 4 cores (`taskset -c 0-3`)
  with `CI=1`, so it runs with the CI settings in `next.config.mjs` (2 page workers, 4 pages each in flight).
- **Versions.** Next.js 16.4.6 (Turbopack), fumadocs-mdx 15.4.10, Node 24.19.0, pnpm 11.28.8.
- **Data.** The docs as `pnpm sync` wrote them on 2026-12-07: 1173 docs pages in English, Russian and Spanish, plus
  the blog. The same synced content for every run.
- **Command.** [`measure.sh`](measure.sh) `<label>` in a cli-docs checkout after `pnpm install` and `pnpm sync`. It
  runs `pnpm exec next build` and samples the RSS of the build's process tree every 2 s. "Cold" means no `.next/`
  folder before the run. Each run went through the machine's shared queue for heavy commands, one build at a time;
  other sessions' tests ran on the other cores, so times can vary by about 10 %.
- **Output check.** [`compare-export.py`](compare-export.py) `<old out> <new out>`.

## Results

### Where the memory went

`next build` compiled all 1173 docs pages into one server chunk of 213 MB. The docs page imported the docs
collection (`lib/source`), and so did `llms.txt`, `llms-full.txt`, `llms.mdx/docs/…`, `api/search/[lang]` and the
sitemap. Turbopack put that chunk into each of their route groups (three in all) and minified each copy. The
minification was the peak: one process at about 20 GB.

A throwaway build in which those routes and the sitemap returned placeholders, and imported nothing from
`lib/source`, peaked at 12.2 GB for the tree and 8.3 GB in its largest process. That settled it: the copies were
the peak, not the docs page itself.

### Before and after, cold

| | main | #866 |
|---|---|---|
| `next build` | 410 s | 212 s |
| compile | 156 s | 108 s |
| static pages | 3838 in 228 s | 2660 in 91 s |
| peak RSS, build process tree | 23.3 GB | 12.2 GB |
| largest process | 19.8 GB | 8.5 GB |
| `pnpm agent-files`, a separate step | none | 177 s, 5.9 GB |

The fix in #866 writes the agent files and the search index in a separate Node process (`scripts/agent-files.ts`) with the
same code, and copies them into `out/` after the build. The two never run at the same time, so the higher of the
two peaks counts: 12.2 GB. On CI the generator runs alongside two docs checks that take about as long and use little
memory.

### On CI

The `build` job of the Deploy workflow, GitHub's standard Linux runner (4 vCPU, 16 GB), wall times from
`gh run view <id> --json jobs`:

| | before: [47839455217](https://github.com/WireCatLabs/cli-docs/actions/runs/47839455217) | before: [47847032466](https://github.com/WireCatLabs/cli-docs/actions/runs/47847032466) | after: [47867990178](https://github.com/WireCatLabs/cli-docs/actions/runs/47867990178) |
|---|---|---|---|
| `next build` | 553 s | 410 s | 320 s |
| `docs:contracts` + `docs:check` (after: with `agent-files` alongside) | 198 s | 136 s | 236 s |
| whole `build` job | 1008 s | 744 s | 845 s |

On CI the generator outlasts the two checks, so that step got 40 to 100 s longer; `next build` got 90 to 230 s
shorter. One run after is a small sample; the two runs before differ by 4 minutes on their own. The gain that
counts is memory, which CI does not log: the hangs came from it, not from time.

An earlier run of main, with tree memory read from the whole session's cgroup (other processes included), gave
423 s and 20.1 GB in the largest process; it agrees with the table.

### Turbopack's build cache

| | compile | `next build` | tree peak |
|---|---|---|---|
| #866, cold | 108 s | 212 s | 12.2 GB |
| #866, warm, one docs page changed | 102 s | 244 s | 10.1 GB |

The cache in `.next/cache/turbopack` was 338 MB. With one page changed, a warm cache saved 6 s of compile; the whole
run took longer because the machine was busier. Almost every deploy changes some page. Restoring and saving
340 MB with `actions/cache` would cost about as much as it saves, so CI keeps no cache and no longer writes one
(`turbopackFileSystemCacheForBuild: false`, as the
[Next docs](https://nextjs.org/docs/app/api-reference/config/next-config-js/turbopackFileSystemCache) advise when
the cache is not kept). Before #866 the CI build spent 25 s writing it.

### Same output

`compare-export.py` against a build of main:

- `llms.txt`, `llms-full.txt`, the 1173 Markdown pages and the 3 search index files: byte for byte the same.
- 1449 HTML pages: all the same once `<script>` blocks and hashed asset paths are removed (1319 differ before
  that, in client chunk names and module ids).
- `sitemap.xml`: the same 1299 entries, in a different order.
- Files: 11562 in each; only the build id folder under `_next/static/` differs.

## What it showed

- One route that imports a large content collection costs a full copy of it in the server bundle. Three such route
  groups tripled the minification work and its memory.
- Files that only need the content (agent files, a search index) can be written outside the bundler, from the same
  code, and copied into the export.
- Turbopack's file cache barely helps a build where most of the time is page generation and every run changes some
  content.
- Command pages served as prebuilt Markdown instead of compiled MDX (the next idea on the list) were not needed: the
  peak is already under 14 GB.

## What was not measured

- Memory on the GitHub runner itself: CI logs no memory peak. The CI numbers are wall times of the Deploy runs.
- The generator's own time on CI: it shares its step with the docs checks, and only the step's total is known.
- Whether the deploys stop hanging: that needs more runs than one.
- Builds with a warm cache and no changed page (not a case CI meets), and more than one changed page.
