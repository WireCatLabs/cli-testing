// usearch (HNSW, outside SQLite) as a reference point on the same vectors and queries as bench.ts. The index file is
// memory-mapped with `view`, so a fresh process reads only the graph pages a search touches. Its JavaScript binding has
// no filtered search: a filter is applied after, on `depth` candidates.
//
//   node usearch.ts build <index file> <data prefix> <f32|f16|i8>
//   node usearch.ts query <index file,quantization> <queries.f32> <depth> <filter json> <first> <last> [passes]
//   node usearch.ts upkeep <index file> <data prefix> <quantization> <count>

import { readFileSync, statSync } from "node:fs"
import { createRequire } from "node:module"
import { performance } from "node:perf_hooks"

const DIMS = 768
const TOP = 50
const home = process.env.USEARCH
if (!home) throw new Error("USEARCH must name the folder usearch is installed in")
const { Index, MetricKind, ScalarKind } = createRequire(`${home}/`)("usearch")

const kinds: Record<string, unknown> = { f32: ScalarKind.F32, f16: ScalarKind.F16, i8: ScalarKind.I8 }
const make = (quantization: string, expansionSearch = 64) =>
  new Index({
    dimensions: DIMS,
    metric: MetricKind.Cos,
    quantization: kinds[quantization],
    connectivity: 16,
    expansion_add: 128,
    expansion_search: expansionSearch,
  })

const readData = (prefix: string) => {
  const bytes = readFileSync(`${prefix}.f32`)
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const metaBytes = readFileSync(`${prefix}.meta`)
  const meta = new BigInt64Array(metaBytes.buffer, metaBytes.byteOffset, metaBytes.byteLength / 8)
  const n = all.length / DIMS
  return { n, all, meta, keys: BigUint64Array.from({ length: n }, (_, i) => BigInt.asUintN(64, meta[i * 3] as bigint)) }
}

const [command, ...args] = process.argv.slice(2)

if (command === "build") {
  const [path, prefix, quantization] = args as [string, string, string]
  const { n, all, keys } = readData(prefix)
  const index = make(quantization)
  const started = performance.now()
  index.add(keys, all, 8)
  const buildMs = performance.now() - started
  const saving = performance.now()
  index.save(path)
  process.stdout.write(
    `${JSON.stringify({ family: `usearch-${quantization}`, n, buildMs, saveMs: performance.now() - saving, bytes: statSync(path).size, maxRssKb: process.resourceUsage().maxRSS })}\n`,
  )
} else if (command === "query") {
  const [target, queriesPath, depth, filterJson, first, last, passes = "1"] = args as string[]
  const [path, quantization] = (target as string).split(",") as [string, string]
  const filter = JSON.parse(filterJson as string) as { chat?: number; since?: number }
  const filtered = filter.chat !== undefined || filter.since !== undefined
  const opened = performance.now()
  const index = make(quantization, Number(depth))
  index.view(path)
  // The filter needs each candidate's chat and time; a store would read them from `messages` by key.
  const metaBytes = filtered ? readFileSync(`${process.env.USEARCH_META}.meta`) : undefined
  const meta = metaBytes && new BigInt64Array(metaBytes.buffer, metaBytes.byteOffset, metaBytes.byteLength / 8)
  const keep = new Set<number>()
  if (meta)
    for (let i = 0; i < meta.length / 3; i++)
      if (
        (filter.chat === undefined || meta[i * 3 + 1] === BigInt(filter.chat)) &&
        (filter.since === undefined || (meta[i * 3 + 2] as bigint) >= BigInt(filter.since))
      )
        keep.add(Number(meta[i * 3]))
  const openMs = performance.now() - opened
  const bytes = readFileSync(queriesPath as string)
  const queries = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const rows: { q: number; pass: number; ms: number; ids: number[] }[] = []
  for (let pass = 1; pass <= Number(passes); pass++)
    for (let q = Number(first); q <= Number(last); q++) {
      const started = performance.now()
      const found = index.search(queries.slice(q * DIMS, (q + 1) * DIMS), filtered ? Number(depth) : TOP, 1)
      const ids = Array.from(found.keys as BigUint64Array, Number)
      rows.push({
        q,
        pass,
        ms: performance.now() - started,
        ids: (filtered ? ids.filter((id) => keep.has(id)) : ids).slice(0, TOP),
      })
    }
  const usage = process.resourceUsage()
  process.stdout.write(`${JSON.stringify({ openMs, readBytes: usage.fsRead * 512, maxRssKb: usage.maxRSS, rows })}\n`)
} else if (command === "upkeep") {
  const [path, prefix, quantization, count] = args as [string, string, string, string]
  const { n, all } = readData(prefix)
  const index = make(quantization)
  let started = performance.now()
  index.load(path)
  const loadMs = performance.now() - started
  const keys = BigUint64Array.from({ length: Number(count) }, (_, i) => 10_000_000_000n + BigInt(i))
  started = performance.now()
  index.add(keys, all.slice((n - Number(count)) * DIMS), 1)
  const insertMs = performance.now() - started
  started = performance.now()
  index.remove(keys)
  const deleteMs = performance.now() - started
  started = performance.now()
  index.save(`${path}.upkeep`)
  const saveMs = performance.now() - started
  process.stdout.write(
    `${JSON.stringify({ family: `usearch-${quantization}`, count: Number(count), loadMs, insertMs, deleteMs, saveMs })}\n`,
  )
} else throw new Error(`unknown command ${command}`)
