// Vector search inside SQLite on one partition of vectors: today's float vec0 against quantized and ANN variants, on
// the same vectors and queries. run.py drives it; each query mode runs in a fresh process so a cold page cache is real.
//
//   node bench.ts build <family> <db> <data prefix> [count] [R]
//   node bench.ts query <family> <db> <queries.f32> <depth> <filter json> <first> <last> [passes]
//   node bench.ts truth <data prefix> <queries.f32> <filters json> <out.json> [count]
//   node bench.ts upkeep <family> <db> <data prefix> <count>
//
// Families: float, int8, bit (today's schema: kind and account partition keys, chat and occurred_at metadata, vectors
// rescored from a rowid table like `embeddings`), rescore-bit, rescore-int8, diskann-binary, diskann-int8 (sqlite-vec
// 0.1.10's index types, which take neither partition keys nor metadata: filters go through `rowid IN`).
// SQLITE_VEC points at the vec0 extension to load.

import { readFileSync, writeFileSync } from "node:fs"
import { performance } from "node:perf_hooks"
import { DatabaseSync } from "node:sqlite"

const DIMS = 768
const TOP = 50
const extension = process.env.SQLITE_VEC
if (!extension) throw new Error("SQLITE_VEC must name the vec0 extension")

interface Filter {
  chat?: number
  since?: number
}

const open = (path: string, readOnly = false) => {
  const database = new DatabaseSync(path, { allowExtension: true, readOnly })
  database.loadExtension(extension)
  return database
}

const readVectors = (prefix: string, count?: number) => {
  const bytes = readFileSync(`${prefix}.f32`)
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const n = Math.min(count ?? Number.POSITIVE_INFINITY, all.length / DIMS)
  const metaBytes = readFileSync(`${prefix}.meta`)
  const meta = new BigInt64Array(metaBytes.buffer, metaBytes.byteOffset, metaBytes.byteLength / 8)
  return {
    n,
    vector: (i: number) => all.subarray(i * DIMS, (i + 1) * DIMS),
    id: (i: number) => meta[i * 3] as bigint,
    chat: (i: number) => meta[i * 3 + 1] as bigint,
    at: (i: number) => meta[i * 3 + 2] as bigint,
  }
}

const readQueries = (path: string) => {
  const bytes = readFileSync(path)
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  return Array.from({ length: all.length / DIMS }, (_, n) => all.slice(n * DIMS, (n + 1) * DIMS))
}

// maxRSS counts memory-mapped file pages with the heap; the split shows what a mapped index really costs.
export const residentKb = () => {
  const status = readFileSync("/proc/self/status", "utf8")
  const field = (name: string) => Number(new RegExp(`${name}:\\s+(\\d+)`).exec(status)?.[1] ?? 0)
  return { rssAnonKb: field("RssAnon"), rssFileKb: field("RssFile") }
}

const blob = (vector: Float32Array | Int8Array) => new Uint8Array(vector.buffer, vector.byteOffset, vector.byteLength)

// Each vector scaled by its own largest value: cosine does not change with a vector's length, so this keeps the most
// resolution. sqlite-vec's own `vec_quantize_int8(v, 'unit')` maps [-1, 1] to 256 steps, about 9 steps for the values
// of a 768-dimension unit vector.
const int8 = (vector: Float32Array) => {
  let most = 0
  for (const value of vector) most = Math.max(most, Math.abs(value))
  return Int8Array.from(vector, (value) => (most === 0 ? 0 : Math.round((value / most) * 127)))
}

const hash = (id: bigint) => id.toString(16).padStart(64, "0")

// <family>-month: the same index with the month (UTC, yyyymm) as a third partition key, so a dated search reads only
// its months' chunks.
const byMonth = (family: string) => family.endsWith("-month")
const base = (family: string) => family.replace(/-month$/, "")
const month = (at: bigint) => {
  const date = new Date(Number(at))
  return BigInt(date.getUTCFullYear() * 100 + date.getUTCMonth() + 1)
}

const prodSchema = (family: string) => {
  const column = {
    float: `float[${DIMS}] distance_metric=cosine`,
    int8: `int8[${DIMS}] distance_metric=cosine`,
    "int8-unit": `int8[${DIMS}] distance_metric=cosine`,
    bit: `bit[${DIMS}]`,
  }[base(family)]
  return `CREATE VIRTUAL TABLE idx USING vec0(kind text partition key, account integer partition key,
    ${byMonth(family) ? "month integer partition key," : ""} chat integer, occurred_at integer, embedding ${column}, +hash text)`
}

const annSchema = (family: string, r: number) => {
  const index = {
    "rescore-bit": "rescore(quantizer=bit, oversample=8)",
    "rescore-int8": "rescore(quantizer=int8, oversample=8)",
    "diskann-binary": `diskann(neighbor_quantizer=binary, n_neighbors=${r})`,
    "diskann-int8": `diskann(neighbor_quantizer=int8, n_neighbors=${r})`,
  }[family]
  if (!index) throw new Error(`unknown family ${family}`)
  return `CREATE VIRTUAL TABLE idx USING vec0(embedding float[${DIMS}] distance_metric=cosine indexed by ${index}, +hash text)`
}

const isProd = (family: string) => ["float", "int8", "int8-unit", "bit"].includes(base(family))

// int8-unit quantizes in SQL with sqlite-vec's own function, as a store trigger could; int8 does it in JS per vector.
const vectorSql = (family: string) =>
  ({ int8: "vec_int8(?)", "int8-unit": "vec_quantize_int8(?, 'unit')", bit: "vec_quantize_binary(?)" })[base(family)] ??
  "?"

const insertRow = (database: DatabaseSync, family: string) => {
  if (isProd(family)) {
    const months = byMonth(family)
    const index = database.prepare(
      `INSERT INTO idx (rowid, kind, account, ${months ? "month, " : ""}chat, occurred_at, embedding, hash)
        VALUES (?, 'message', 1, ${months ? "?, " : ""}?, ?, ${vectorSql(family)}, ?)`,
    )
    const vectors = database.prepare("INSERT INTO vectors (id, vector) VALUES (?, ?)")
    return (id: bigint, chat: bigint, at: bigint, vector: Float32Array) => {
      vectors.run(id, blob(vector))
      const quantized = blob(family === "int8" ? int8(vector) : vector)
      if (months) index.run(id, month(at), chat, at, quantized, hash(id))
      else index.run(id, chat, at, quantized, hash(id))
    }
  }
  const index = database.prepare("INSERT INTO idx (rowid, embedding, hash) VALUES (?, ?, ?)")
  const meta = database.prepare("INSERT INTO meta (id, chat, at) VALUES (?, ?, ?)")
  return (id: bigint, chat: bigint, at: bigint, vector: Float32Array) => {
    meta.run(id, chat, at)
    index.run(id, blob(vector), hash(id))
  }
}

const build = (family: string, path: string, prefix: string, count?: number, r = 64) => {
  const data = readVectors(prefix, count)
  const database = open(path)
  database.exec("PRAGMA journal_mode = WAL")
  // Stand-ins for `embeddings` (vectors by key, for the rescore) and `messages` (chat and time, for filters).
  database.exec(isProd(family) ? "CREATE TABLE vectors (id INTEGER PRIMARY KEY, vector BLOB NOT NULL)" : "")
  database.exec(
    isProd(family)
      ? prodSchema(family)
      : `CREATE TABLE meta (id INTEGER PRIMARY KEY, chat INTEGER, at INTEGER);
         CREATE INDEX meta_chat_at ON meta (chat, at); CREATE INDEX meta_at ON meta (at); ${annSchema(family, r)}`,
  )
  const insert = insertRow(database, family)
  const started = performance.now()
  const BATCH = 1_000
  let lastReport = started
  for (let from = 0; from < data.n; from += BATCH) {
    database.exec("BEGIN")
    for (let i = from; i < Math.min(data.n, from + BATCH); i++)
      insert(data.id(i), data.chat(i), data.at(i), data.vector(i))
    database.exec("COMMIT")
    if (performance.now() - lastReport > 10_000) {
      lastReport = performance.now()
      process.stderr.write(`${from + BATCH}/${data.n} ${((lastReport - started) / 1000).toFixed(0)} s\n`)
    }
  }
  const buildMs = performance.now() - started
  database.exec("PRAGMA wal_checkpoint(TRUNCATE)")
  const parts = database
    .prepare(
      `SELECT CASE WHEN name = 'vectors' THEN 'vectors' WHEN name LIKE 'meta%' THEN 'meta'
          WHEN name LIKE 'idx%' THEN 'index' ELSE 'other' END AS part, sum(pgsize) AS bytes
        FROM dbstat GROUP BY part`,
    )
    .all() as { part: string; bytes: number }[]
  const tables = database
    .prepare("SELECT name, sum(pgsize) AS bytes FROM dbstat WHERE name LIKE 'idx%' GROUP BY name ORDER BY bytes DESC")
    .all()
  database.close()
  process.stdout.write(
    `${JSON.stringify({ family, n: data.n, r, buildMs, bytes: Object.fromEntries(parts.map((p) => [p.part, p.bytes])), tables })}\n`,
  )
}

const dot = (a: Float32Array, b: Float32Array) => {
  let sum = 0
  for (let n = 0; n < a.length; n++) sum += (a[n] as number) * (b[n] as number)
  return sum
}

const floats = (bytes: Uint8Array) =>
  new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))

// One query as the messages lane would run it: candidates from the index, their float vectors read by key, scored.
const searcher = (family: string, database: DatabaseSync, depth: number, filter: Filter) => {
  const vectorsOf = isProd(family)
    ? database.prepare("SELECT id, vector FROM vectors WHERE id IN (SELECT value FROM json_each(?))")
    : undefined
  const rescore = (query: Float32Array, ids: number[]) =>
    ((vectorsOf?.all(JSON.stringify(ids)) ?? []) as { id: number; vector: Uint8Array }[])
      .map(({ id, vector }) => ({ id: Number(id), score: dot(query, floats(vector)) }))
      .sort((a, b) => b.score - a.score)
      .slice(0, TOP)
      .map(({ id }) => id)
  const extra = [
    filter.chat === undefined ? [] : [BigInt(filter.chat)],
    filter.since === undefined ? [] : [BigInt(filter.since)],
  ].flat()
  if (isProd(family)) {
    const match = vectorSql(family)
    const knn = database.prepare(
      `SELECT rowid AS id, hash, distance FROM idx WHERE embedding MATCH ${match} AND k = ? AND kind = 'message' AND account = 1
        ${filter.chat === undefined ? "" : "AND chat = ?"} ${filter.since === undefined ? "" : "AND occurred_at >= ?"}
        ${byMonth(family) && filter.since !== undefined ? "AND month >= ?" : ""}`,
    )
    const months = byMonth(family) && filter.since !== undefined ? [month(BigInt(filter.since))] : []
    return (query: Float32Array) => {
      const ids = (
        knn.all(blob(family === "int8" ? int8(query) : query), BigInt(depth), ...extra, ...months) as { id: number }[]
      ).map(({ id }) => Number(id))
      return rescore(query, ids)
    }
  }
  const filtered = filter.chat !== undefined || filter.since !== undefined
  const where = [filter.chat === undefined ? "" : "chat = ?", filter.since === undefined ? "" : "at >= ?"].filter(
    Boolean,
  )
  const rowFilter = filtered ? `AND rowid IN (SELECT id FROM meta WHERE ${where.join(" AND ")})` : ""
  if (family.startsWith("rescore")) {
    database.exec(`INSERT INTO idx (idx) VALUES ('oversample=${Math.max(1, Math.round(depth / TOP))}')`)
    const knn = database.prepare(
      `SELECT rowid AS id, hash, distance FROM idx WHERE embedding MATCH ? AND k = ? ${rowFilter}`,
    )
    return (query: Float32Array) =>
      (knn.all(blob(query), BigInt(TOP), ...extra) as { id: number }[]).map(({ id }) => Number(id))
  }
  // DiskANN: `depth` is the search list (L). It ignores a rowid filter (see the README), so a filter is applied after,
  // on L candidates, as the most it can hand back.
  database.exec(`INSERT INTO idx (idx) VALUES ('search_list_size_search=${depth}')`)
  const k = filtered ? depth : TOP
  const knn = database.prepare("SELECT rowid AS id, hash, distance FROM idx WHERE embedding MATCH ? AND k = ?")
  const keep = filtered
    ? database.prepare(`SELECT id FROM meta WHERE id IN (SELECT value FROM json_each(?)) AND ${where.join(" AND ")}`)
    : undefined
  return (query: Float32Array) => {
    const ids = (knn.all(blob(query), BigInt(k)) as { id: number }[]).map(({ id }) => Number(id))
    if (!keep) return ids
    const kept = new Set((keep.all(JSON.stringify(ids), ...extra) as { id: number }[]).map(({ id }) => Number(id)))
    return ids.filter((id) => kept.has(id)).slice(0, TOP)
  }
}

const query = (
  family: string,
  path: string,
  queriesPath: string,
  depth: number,
  filter: Filter,
  first: number,
  last: number,
  passes: number,
) => {
  const opened = performance.now()
  const database = open(path, !family.startsWith("rescore") && !family.startsWith("diskann"))
  const queries = readQueries(queriesPath)
  const search = searcher(family, database, depth, filter)
  const openMs = performance.now() - opened
  const rows: { q: number; pass: number; ms: number; ids: number[] }[] = []
  for (let pass = 1; pass <= passes; pass++)
    for (let q = first; q <= last; q++) {
      const started = performance.now()
      const ids = search(queries[q] as Float32Array)
      rows.push({ q, pass, ms: performance.now() - started, ids })
    }
  const usage = process.resourceUsage()
  const memory = residentKb()
  database.close()
  process.stdout.write(
    `${JSON.stringify({ openMs, readBytes: usage.fsRead * 512, maxRssKb: usage.maxRSS, ...memory, rows })}\n`,
  )
}

const truth = (prefix: string, queriesPath: string, filtersPath: string, out: string, count?: number) => {
  const data = readVectors(prefix, count)
  const queries = readQueries(queriesPath)
  const filters = JSON.parse(readFileSync(filtersPath, "utf8")) as Record<string, Filter>
  const result: Record<string, { size: number; top: number[][] }> = {}
  for (const [name, filter] of Object.entries(filters)) {
    const rows: number[] = []
    for (let i = 0; i < data.n; i++)
      if (
        (filter.chat === undefined || data.chat(i) === BigInt(filter.chat)) &&
        (filter.since === undefined || data.at(i) >= BigInt(filter.since))
      )
        rows.push(i)
    result[name] = {
      size: rows.length,
      top: queries.map((q) =>
        rows
          .map((i) => ({ id: Number(data.id(i)), score: dot(q, data.vector(i)) }))
          .sort((a, b) => b.score - a.score)
          .slice(0, TOP)
          .map(({ id }) => id),
      ),
    }
  }
  writeFileSync(out, JSON.stringify(result))
}

// New messages arrive all the time: the cost of adding `count` vectors to a built index and of deleting them again.
const upkeep = (family: string, path: string, prefix: string, count: number) => {
  const data = readVectors(prefix)
  const database = open(path)
  const insert = insertRow(database, family)
  const base = 10_000_000_000n
  const timed = (work: () => void) => {
    const started = performance.now()
    database.exec("BEGIN")
    work()
    database.exec("COMMIT")
    return performance.now() - started
  }
  const insertMs = timed(() => {
    for (let i = 0; i < count; i++) insert(base + BigInt(i), data.chat(i), data.at(i), data.vector(data.n - 1 - i))
  })
  const removeIndex = database.prepare("DELETE FROM idx WHERE rowid = ?")
  const removeSide = database.prepare(
    isProd(family) ? "DELETE FROM vectors WHERE id = ?" : "DELETE FROM meta WHERE id = ?",
  )
  const deleteMs = timed(() => {
    for (let i = 0; i < count; i++) {
      removeIndex.run(base + BigInt(i))
      removeSide.run(base + BigInt(i))
    }
  })
  database.close()
  process.stdout.write(`${JSON.stringify({ family, count, insertMs, deleteMs })}\n`)
}

const [command, ...args] = process.argv.slice(2)
const number = (value: string | undefined) => (value ? Number(value) : undefined)
if (command === "build")
  build(args[0] as string, args[1] as string, args[2] as string, number(args[3]), number(args[4]))
else if (command === "query")
  query(
    args[0] as string,
    args[1] as string,
    args[2] as string,
    Number(args[3]),
    JSON.parse(args[4] as string) as Filter,
    Number(args[5]),
    Number(args[6]),
    Number(args[7] ?? 1),
  )
else if (command === "truth")
  truth(args[0] as string, args[1] as string, args[2] as string, args[3] as string, number(args[4]))
else if (command === "upkeep") upkeep(args[0] as string, args[1] as string, args[2] as string, Number(args[3]))
else throw new Error(`unknown command ${command}`)
