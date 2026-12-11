// LanceDB as it ships: one table (id, chat, account, kind, occurred_at, vector), a vector index (IVF_PQ or
// IVF_HNSW_SQ, cosine), btree indexes on chat and occurred_at, and its default prefilter `.where(...)`.
//
//   node lance.ts build <folder> <data prefix> <ivfpq|hnswsq>
//   node lance.ts query <folder,options> <queries.f32> <depth> <filter json> <first> <last> [passes]
//   node lance.ts upkeep <folder> <data prefix> <count>
//   node lance.ts steady <folder> <data prefix> <count>
//
// Query options, colon separated: ivfpq|hnswsq, refine=<factor>, maxprobes=<n>. Depth is nprobes for IVF_PQ and ef
// for IVF_HNSW_SQ; 0 keeps LanceDB's default. LANCE names the folder @lancedb/lancedb and apache-arrow are installed
// in.

import { readdirSync, readFileSync, statSync } from "node:fs"
import { createRequire } from "node:module"
import { join } from "node:path"
import { performance } from "node:perf_hooks"

const DIMS = 768
const TOP = 50
const home = process.env.LANCE
if (!home) throw new Error("LANCE must name the folder @lancedb/lancedb is installed in")
const load = createRequire(`${home}/`)
const lancedb = load("@lancedb/lancedb")
const arrow = load("apache-arrow")

interface Filter {
  chat?: number
  since?: number
}

const residentKb = () => {
  const status = readFileSync("/proc/self/status", "utf8")
  const field = (name: string) => Number(new RegExp(`${name}:\\s+(\\d+)`).exec(status)?.[1] ?? 0)
  return { rssAnonKb: field("RssAnon"), rssFileKb: field("RssFile") }
}

const folderBytes = (folder: string): number =>
  readdirSync(folder, { withFileTypes: true }).reduce(
    (sum, entry) =>
      sum + (entry.isDirectory() ? folderBytes(join(folder, entry.name)) : statSync(join(folder, entry.name)).size),
    0,
  )

const readData = (prefix: string) => {
  const bytes = readFileSync(`${prefix}.f32`)
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const metaBytes = readFileSync(`${prefix}.meta`)
  const meta = new BigInt64Array(metaBytes.buffer, metaBytes.byteOffset, metaBytes.byteLength / 8)
  return { n: all.length / DIMS, all, meta }
}

const batch = (ids: BigInt64Array, chats: BigInt64Array, times: BigInt64Array, vectors: Float32Array) => {
  const n = ids.length
  const item = new arrow.Field("item", new arrow.Float32(), true)
  const vectorType = new arrow.FixedSizeList(DIMS, item)
  const values = arrow.makeData({ type: new arrow.Float32(), length: n * DIMS, data: vectors })
  return new arrow.Table({
    id: arrow.makeVector(ids),
    chat: arrow.makeVector(chats),
    account: arrow.makeVector(new Int32Array(n).fill(1)),
    kind: arrow.vectorFromArray(new Array(n).fill("message"), new arrow.Utf8()),
    occurred_at: arrow.makeVector(times),
    vector: arrow.makeVector(arrow.makeData({ type: vectorType, length: n, nullCount: 0, child: values })),
  })
}

const slice = (data: ReturnType<typeof readData>, from: number, to: number, idOffset = 0n, vectorFrom = from) => {
  const ids = new BigInt64Array(to - from)
  const chats = new BigInt64Array(to - from)
  const times = new BigInt64Array(to - from)
  for (let i = from; i < to; i++) {
    ids[i - from] = (data.meta[i * 3] as bigint) + idOffset
    chats[i - from] = data.meta[i * 3 + 1] as bigint
    times[i - from] = data.meta[i * 3 + 2] as bigint
  }
  const vectors = data.all.slice(vectorFrom * DIMS, (vectorFrom + to - from) * DIMS)
  return batch(ids, chats, times, vectors)
}

const vectorIndex = (kind: string) =>
  kind === "ivfpq" ? lancedb.Index.ivfPq({ distanceType: "cosine" }) : lancedb.Index.hnswSq({ distanceType: "cosine" })

const build = async (folder: string, prefix: string, kind: string) => {
  const data = readData(prefix)
  const db = await lancedb.connect(folder)
  let started = performance.now()
  const STEP = 50_000
  const table = await db.createTable("vectors", slice(data, 0, Math.min(STEP, data.n)))
  for (let from = STEP; from < data.n; from += STEP) await table.add(slice(data, from, Math.min(data.n, from + STEP)))
  const writeMs = performance.now() - started
  const rawBytes = folderBytes(folder)
  started = performance.now()
  await table.createIndex("vector", { config: vectorIndex(kind) })
  const vectorIndexMs = performance.now() - started
  started = performance.now()
  await table.createIndex("chat", { config: lancedb.Index.btree() })
  await table.createIndex("occurred_at", { config: lancedb.Index.btree() })
  const scalarIndexMs = performance.now() - started
  const indices = await table.listIndices()
  process.stdout.write(
    `${JSON.stringify({ family: `lance-${kind}`, n: data.n, writeMs, vectorIndexMs, scalarIndexMs, rawBytes, bytes: folderBytes(folder), indices, maxRssKb: process.resourceUsage().maxRSS })}\n`,
  )
}

const condition = (filter: Filter) =>
  [
    filter.chat === undefined ? "" : `chat = ${Number(filter.chat)}`,
    filter.since === undefined ? "" : `occurred_at >= ${Number(filter.since)}`,
  ]
    .filter(Boolean)
    .join(" AND ")

const query = async (
  target: string,
  queriesPath: string,
  depth: number,
  filter: Filter,
  first: number,
  last: number,
  passes: number,
) => {
  const [folder, optionText = ""] = target.split(",") as [string, string?]
  const options = optionText.split(":")
  const option = (name: string) => options.find((o) => o.startsWith(`${name}=`))?.slice(name.length + 1)
  const opened = performance.now()
  const db = await lancedb.connect(folder)
  const table = await db.openTable("vectors")
  const openMs = performance.now() - opened
  const bytes = readFileSync(queriesPath)
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const where = condition(filter)
  const rows: { q: number; pass: number; ms: number; ids: number[]; note: Record<string, string> }[] = []
  for (let pass = 1; pass <= passes; pass++)
    for (let q = first; q <= last; q++) {
      const started = performance.now()
      let search = table
        .vectorSearch(all.slice(q * DIMS, (q + 1) * DIMS))
        .distanceType("cosine")
        .select(["id", "_distance"])
        .limit(TOP)
      if (depth > 0) search = options.includes("ivfpq") ? search.nprobes(depth) : search.ef(depth)
      if (option("refine")) search = search.refineFactor(Number(option("refine")))
      if (option("maxprobes")) search = search.maximumNprobes(Number(option("maxprobes")))
      if (where) search = search.where(where)
      const found = (await search.toArray()) as { id: bigint }[]
      const ids = found.map(({ id }) => Number(id))
      rows.push({
        q,
        pass,
        ms: performance.now() - started,
        ids,
        note: { returned: ids.length >= TOP ? "full" : ids.length >= 10 ? "10-49" : "<10" },
      })
    }
  const usage = process.resourceUsage()
  process.stdout.write(
    `${JSON.stringify({ openMs, readBytes: usage.fsRead * 512, maxRssKb: usage.maxRSS, ...residentKb(), rows })}\n`,
  )
}

const timed = async (work: () => Promise<unknown>) => {
  const started = performance.now()
  await work()
  return performance.now() - started
}

// New rows land in a new data file outside the vector index until `optimize` folds them in; every write is a new
// table version that keeps the old files until a cleanup.
const upkeep = async (folder: string, prefix: string, count: number) => {
  const data = readData(prefix)
  const db = await lancedb.connect(folder)
  const table = await db.openTable("vectors")
  const base = 10_000_000_000n
  const before = folderBytes(folder)
  const rows = slice(data, 0, count, base, data.n - count)
  const insert = await timed(() => table.add(rows))
  const afterInsert = folderBytes(folder)
  const stats = await table.indexStats("vector_idx")
  const optimizeInsert = await timed(() => table.optimize())
  const indexed = await table.indexStats("vector_idx")
  const update = await timed(() =>
    table
      .mergeInsert("id")
      .whenMatchedUpdateAll()
      .execute(slice(data, 0, count, base, 0)),
  )
  const remove = await timed(() => table.delete(`id >= ${base}`))
  const afterDelete = folderBytes(folder)
  const versions = (await table.listVersions()).length
  const optimizeCleanup = await timed(() => table.optimize({ cleanupOlderThan: new Date() }))
  const afterOptimize = folderBytes(folder)
  process.stdout.write(
    `${JSON.stringify({ family: "lance", count, insert, optimizeInsert, update, remove, optimizeCleanup, before, afterInsert, afterDelete, afterOptimize, versions, unindexedAfterInsert: stats?.numUnindexedRows, unindexedAfterOptimize: indexed?.numUnindexedRows })}\n`,
  )
}

// The same changes on a table that was already compacted, as a store would see them day to day; and whether rows
// that are not in the vector index yet come back from a search.
const steady = async (folder: string, prefix: string, count: number) => {
  const data = readData(prefix)
  const db = await lancedb.connect(folder)
  const table = await db.openTable("vectors")
  const settle = await timed(() => table.optimize({ cleanupOlderThan: new Date() }))
  const before = folderBytes(folder)
  const base = 20_000_000_000n
  const insert = await timed(() => table.add(slice(data, 0, count, base, data.n - count)))
  const probe = data.all.slice((data.n - 1) * DIMS, data.n * DIMS)
  const found = (await table
    .vectorSearch(probe)
    .distanceType("cosine")
    .nprobes(100)
    .refineFactor(100)
    .select(["id", "_distance"])
    .limit(TOP)
    .toArray()) as { id: bigint }[]
  // The probe is the last stored vector, now also the copy added under a new key. Forwarded and repeated messages
  // share a vector, so the copy can tie with many old rows: any new key among the first 50 counts.
  const newRowFound = found.some(({ id }) => id >= base)
  const optimizeInsert = await timed(() => table.optimize())
  const afterInsert = folderBytes(folder)
  const remove = await timed(() => table.delete(`id >= ${base}`))
  const optimizeDelete = await timed(() => table.optimize({ cleanupOlderThan: new Date() }))
  const afterDelete = folderBytes(folder)
  const vector = (await table.listIndices()).find((index: { name: string }) => index.name === "vector_idx")
  process.stdout.write(
    `${JSON.stringify({ family: "lance-steady", count, settle, insert, newRowFound, optimizeInsert, remove, optimizeDelete, before, afterInsert, afterDelete, vector })}\n`,
  )
}

const [command, ...args] = process.argv.slice(2) as string[]
if (command === "build") await build(args[0] as string, args[1] as string, args[2] as string)
else if (command === "query")
  await query(
    args[0] as string,
    args[1] as string,
    Number(args[2]),
    JSON.parse(args[3] as string) as Filter,
    Number(args[4]),
    Number(args[5]),
    Number(args[6] ?? 1),
  )
else if (command === "upkeep") await upkeep(args[0] as string, args[1] as string, Number(args[2]))
else if (command === "steady") await steady(args[0] as string, args[1] as string, Number(args[2]))
else throw new Error(`unknown command ${command}`)
