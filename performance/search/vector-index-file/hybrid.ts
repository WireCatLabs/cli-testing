// usearch HNSW in a file next to SQLite, with a query planner: SQLite counts the rows a filter leaves; at or below N
// it scores just those rows exactly from their stored vectors, above N it asks the HNSW file for candidates, checks
// them against SQLite and asks for more until enough pass. The SQLite file stands in for the store: `meta` for chunks
// and messages (chat, time, content hash; indexes on chat+time and time), `embeddings` keyed by (model, content_hash)
// as in the store, and `vectors8` (int8 copies by id) for the int8 exact path.
//
//   node hybrid.ts store <sqlite> <data prefix>
//   node hybrid.ts build <sqlite> <index file> <f16|i8> [threads]
//   node hybrid.ts query <sqlite,index file,options> <queries.f32> <ef> <filter json> <first> <last> [passes]
//   node hybrid.ts upkeep <sqlite> <index file> <f16|i8> <data prefix> <count>
//   node hybrid.ts catchup <sqlite> <index file> <f16|i8> <count>
//
// Query options, colon separated: f16|i8, view|load, n=<threshold>, exact=f32|i8, oversample=<x>, kmax=<most
// candidates>.
// n=0 always asks the index; n=Infinity always scores exactly.

import { createHash } from "node:crypto"
import { readFileSync, renameSync, statSync, unlinkSync } from "node:fs"
import { createRequire } from "node:module"
import { performance } from "node:perf_hooks"
import { DatabaseSync } from "node:sqlite"

const DIMS = 768
const TOP = 50
const MODEL = "local:embeddinggemma:768"
const home = process.env.USEARCH
if (!home) throw new Error("USEARCH must name the folder usearch is installed in")
const { Index, MetricKind, ScalarKind } = createRequire(`${home}/`)("usearch")

interface Filter {
  chat?: number
  since?: number
}

const residentKb = () => {
  const status = readFileSync("/proc/self/status", "utf8")
  const field = (name: string) => Number(new RegExp(`${name}:\\s+(\\d+)`).exec(status)?.[1] ?? 0)
  return { rssAnonKb: field("RssAnon"), rssFileKb: field("RssFile") }
}

const makeIndex = (quantization: string, expansionSearch = 64) =>
  new Index({
    dimensions: DIMS,
    metric: MetricKind.Cos,
    quantization: { f16: ScalarKind.F16, i8: ScalarKind.I8 }[quantization],
    connectivity: 16,
    expansion_add: 128,
    expansion_search: expansionSearch,
  })

// Content hashes in the store are sha256 of the text: random, so lookups by hash land on random index pages.
const hashOf = (id: bigint) => createHash("sha256").update(String(id)).digest("hex")

const blob = (vector: Float32Array | Int8Array) => new Uint8Array(vector.buffer, vector.byteOffset, vector.byteLength)
const floats = (bytes: Uint8Array) =>
  new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
// One scale for every vector, so int8 dot products rank candidates without a per-vector factor: the values of a
// 768-dimension unit vector stay well inside ±1/8, and the few beyond are clipped. The top 100 are rescored by floats.
const int8 = (vector: Float32Array) =>
  Int8Array.from(vector, (value) => Math.max(-127, Math.min(127, Math.round(value * 127 * 8))))

const dot = (a: ArrayLike<number>, b: ArrayLike<number>) => {
  let sum = 0
  for (let n = 0; n < a.length; n++) sum += (a[n] as number) * (b[n] as number)
  return sum
}

const where = (filter: Filter) => {
  const parts = [filter.chat === undefined ? "" : "m.chat = ?", filter.since === undefined ? "" : "m.at >= ?"].filter(
    Boolean,
  )
  const args = [filter.chat, filter.since]
    .filter((value) => value !== undefined)
    .map((value) => BigInt(value as number))
  return { sql: parts.length ? parts.join(" AND ") : "1", args }
}

const addRows = (database: DatabaseSync) => {
  const meta = database.prepare("INSERT INTO meta (id, chat, at, hash) VALUES (?, ?, ?, ?)")
  const embedding = database.prepare(
    "INSERT INTO embeddings (model, content_hash, dims, vector, created_at, updated_at) VALUES (?, ?, ?, ?, 0, 0)",
  )
  const small = database.prepare("INSERT INTO vectors8 (id, vector) VALUES (?, ?)")
  return (id: bigint, chat: bigint, at: bigint, vector: Float32Array) => {
    const hash = hashOf(id)
    meta.run(id, chat, at, hash)
    embedding.run(MODEL, hash, DIMS, blob(vector))
    small.run(id, blob(int8(vector)))
  }
}

const readData = (prefix: string) => {
  const bytes = readFileSync(`${prefix}.f32`)
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const metaBytes = readFileSync(`${prefix}.meta`)
  const meta = new BigInt64Array(metaBytes.buffer, metaBytes.byteOffset, metaBytes.byteLength / 8)
  return { n: all.length / DIMS, all, meta }
}

const store = (path: string, prefix: string) => {
  const { n, all, meta } = readData(prefix)
  const database = new DatabaseSync(path)
  database.exec(`PRAGMA journal_mode = WAL;
    CREATE TABLE meta (id INTEGER PRIMARY KEY, chat INTEGER NOT NULL, at INTEGER NOT NULL, hash TEXT NOT NULL);
    CREATE INDEX meta_chat_at ON meta (chat, at); CREATE INDEX meta_at ON meta (at);
    CREATE TABLE embeddings (model TEXT NOT NULL, content_hash TEXT NOT NULL, dims INTEGER NOT NULL, vector BLOB NOT NULL,
      created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, PRIMARY KEY (model, content_hash));
    CREATE TABLE vectors8 (id INTEGER PRIMARY KEY, vector BLOB NOT NULL);
    CREATE TABLE vector_files (file TEXT PRIMARY KEY, through_id INTEGER NOT NULL, count INTEGER NOT NULL,
      built_at INTEGER NOT NULL)`)
  const add = addRows(database)
  const started = performance.now()
  for (let from = 0; from < n; from += 1_000) {
    database.exec("BEGIN")
    for (let i = from; i < Math.min(n, from + 1_000); i++)
      add(
        meta[i * 3] as bigint,
        meta[i * 3 + 1] as bigint,
        meta[i * 3 + 2] as bigint,
        all.subarray(i * DIMS, (i + 1) * DIMS),
      )
    database.exec("COMMIT")
  }
  const storeMs = performance.now() - started
  database.exec("PRAGMA wal_checkpoint(TRUNCATE)")
  const sizes = database
    .prepare("SELECT name, sum(pgsize) AS bytes FROM dbstat GROUP BY name ORDER BY bytes DESC")
    .all()
  database.close()
  process.stdout.write(`${JSON.stringify({ n, storeMs, sizes })}\n`)
}

// Reads every vector the store keeps, in key order, and builds the file: what a missing or broken file costs.
const readAll = (database: DatabaseSync, after = -1n) => {
  const rows = database
    .prepare(
      `SELECT m.id AS id, e.vector AS vector FROM meta m JOIN embeddings e ON e.model = ? AND e.content_hash = m.hash
        WHERE m.id > ? ORDER BY m.id`,
    )
    .iterate(MODEL, after) as Iterable<{ id: number | bigint; vector: Uint8Array }>
  const ids: bigint[] = []
  const chunks: Float32Array[] = []
  for (const { id, vector } of rows) {
    ids.push(BigInt(id))
    chunks.push(floats(vector))
  }
  const flat = new Float32Array(ids.length * DIMS)
  for (const [n, chunk] of chunks.entries()) flat.set(chunk, n * DIMS)
  return { keys: BigUint64Array.from(ids, (id) => BigInt.asUintN(64, id)), flat, last: ids.at(-1) ?? after }
}

// A temporary file and a rename, so a crash or a second process never sees half a file.
const saveAtomically = (index: { save(path: string): void }, path: string) => {
  const temporary = `${path}.${process.pid}.tmp`
  index.save(temporary)
  renameSync(temporary, path)
}

const build = (sqlite: string, path: string, quantization: string, threads = 8, skipLast = 0) => {
  const database = new DatabaseSync(sqlite)
  let started = performance.now()
  const { keys, flat } = readAll(database)
  const readMs = performance.now() - started
  const n = keys.length - skipLast
  const index = makeIndex(quantization)
  started = performance.now()
  index.add(keys.subarray(0, n), flat.subarray(0, n * DIMS), threads)
  const addMs = performance.now() - started
  started = performance.now()
  saveAtomically(index, path)
  const saveMs = performance.now() - started
  database
    .prepare("INSERT OR REPLACE INTO vector_files (file, through_id, count, built_at) VALUES (?, ?, ?, ?)")
    .run(path, keys[n - 1] as bigint, n, Date.now())
  database.close()
  process.stdout.write(
    `${JSON.stringify({ family: `hybrid-${quantization}`, n, threads, readMs, addMs, saveMs, bytes: statSync(path).size, maxRssKb: process.resourceUsage().maxRSS })}\n`,
  )
}

const query = (
  target: string,
  queriesPath: string,
  ef: number,
  filter: Filter,
  first: number,
  last: number,
  passes: number,
) => {
  const [sqlite, path, optionText = ""] = target.split(",") as [string, string, string?]
  const options = optionText.split(":")
  const quantization = options.includes("i8") ? "i8" : "f16"
  const option = (name: string, fallback: string) =>
    options.find((o) => o.startsWith(`${name}=`))?.slice(name.length + 1) ?? fallback
  const threshold = Number(option("n", "20000"))
  const exactKind = option("exact", "f32")
  const oversample = Number(option("oversample", "2"))
  // Past this many candidates an HNSW search costs about what scoring every row does (warm pilot: k 26,000 took
  // 0.5–3 s), so the loop stops and returns what passed.
  const maxK = Number(option("kmax", "20000"))
  const opened = performance.now()
  const database = new DatabaseSync(sqlite, { readOnly: true })
  const index = makeIndex(quantization, ef)
  if (options.includes("load")) index.load(path)
  else index.view(path)
  const total = index.size() as number
  const openMs = performance.now() - opened
  const { sql, args } = where(filter)
  const filtered = filter.chat !== undefined || filter.since !== undefined
  const counter = database.prepare(`SELECT count(*) AS n FROM meta m WHERE ${sql}`)
  const exactF32 = database.prepare(
    `SELECT m.id AS id, e.vector AS vector FROM meta m JOIN embeddings e ON e.model = ? AND e.content_hash = m.hash
      WHERE ${sql}`,
  )
  const exactI8 = database.prepare(
    `SELECT m.id AS id, v.vector AS vector FROM meta m JOIN vectors8 v ON v.id = m.id WHERE ${sql}`,
  )
  const vectorsOf = database.prepare(
    `SELECT m.id AS id, e.vector AS vector FROM meta m JOIN embeddings e ON e.model = ? AND e.content_hash = m.hash
      WHERE m.id IN (SELECT value FROM json_each(?))`,
  )
  // Candidates that still exist and pass the filter, with their float vectors for the final order: a deleted
  // message never surfaces even while the file still holds it.
  const passing = database.prepare(
    `SELECT m.id AS id, e.vector AS vector FROM meta m JOIN embeddings e ON e.model = ? AND e.content_hash = m.hash
      WHERE m.id IN (SELECT value FROM json_each(?)) AND ${sql}`,
  )
  // Streams the rows and keeps only the best `keep`, so scoring 150,000 rows holds 100 in memory, not 150,000.
  const best = (
    rows: Iterable<{ id: number | bigint; vector: Uint8Array }>,
    score: (bytes: Uint8Array) => number,
    keep: number,
  ) => {
    const top: { id: number; score: number }[] = []
    for (const { id, vector } of rows) {
      const value = score(vector)
      if (top.length === keep && value <= (top[keep - 1] as { score: number }).score) continue
      if (top.length === keep) top.pop()
      top.push({ id: Number(id), score: value })
      top.sort((a, b) => b.score - a.score)
    }
    return top.map(({ id }) => id)
  }
  const asFloats = (bytes: Uint8Array) =>
    bytes.byteOffset % 4 === 0 ? new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4) : floats(bytes)
  const ranked = (query: Float32Array, rows: Iterable<{ id: number | bigint; vector: Uint8Array }>) =>
    best(rows, (bytes) => dot(query, asFloats(bytes)), TOP)
  const queries = readFileSync(queriesPath)
  const all = new Float32Array(queries.buffer, queries.byteOffset, queries.byteLength / 4)
  const rows: { q: number; pass: number; ms: number; ids: number[]; note: Record<string, string | number> }[] = []
  for (let pass = 1; pass <= passes; pass++)
    for (let q = first; q <= last; q++) {
      const vector = all.slice(q * DIMS, (q + 1) * DIMS)
      const started = performance.now()
      let ids: number[]
      let note: Record<string, string | number>
      const size = filtered ? (counter.get(...args) as { n: number }).n : total
      if (filtered && size <= threshold) {
        if (exactKind === "i8") {
          const small = int8(vector)
          const candidates = best(
            exactI8.iterate(...args) as Iterable<{ id: number; vector: Uint8Array }>,
            (bytes) => dot(small, new Int8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength)),
            100,
          )
          ids = ranked(vector, vectorsOf.all(MODEL, JSON.stringify(candidates)) as never)
        } else ids = ranked(vector, exactF32.iterate(MODEL, ...args) as never)
        note = { path: "exact" }
      } else {
        const most = Math.min(total, maxK)
        let k = filtered ? Math.min(most, Math.ceil((TOP * oversample * total) / Math.max(1, size))) : TOP * oversample
        let rounds = 0
        let kept: { id: number | bigint; vector: Uint8Array }[] = []
        for (;;) {
          rounds++
          const found = index.search(vector, k, 1)
          const keys = Array.from(found.keys as BigUint64Array, Number).filter((key) => key >= 0)
          kept = passing.all(MODEL, JSON.stringify(keys), ...args) as never
          if (kept.length >= TOP || k >= most) break
          k = Math.min(most, k * 4)
        }
        ids = ranked(vector, kept)
        note = { path: "ann", rounds, k: k >= 10_000 ? "10k+" : k >= 1_000 ? "1k+" : "<1k" }
        if (kept.length < 10) note.short = "yes"
      }
      rows.push({ q, pass, ms: performance.now() - started, ids, note: { ...note, size } })
    }
  const usage = process.resourceUsage()
  const memory = residentKb()
  database.close()
  for (const row of rows) delete row.note.size
  process.stdout.write(
    `${JSON.stringify({ openMs, readBytes: usage.fsRead * 512, maxRssKb: usage.maxRSS, ...memory, rows })}\n`,
  )
}

const timed = (work: () => unknown) => {
  const started = performance.now()
  const result = work()
  return { ms: performance.now() - started, result }
}

// New messages and deletions: the SQLite side in one transaction, then the file. A viewed (memory-mapped) file is
// read-only, so a change means loading it all, changing it and writing a new file.
const upkeep = (sqlite: string, path: string, quantization: string, prefix: string, count: number) => {
  const { n, all, meta } = readData(prefix)
  const database = new DatabaseSync(sqlite)
  const base = 10_000_000_000n
  const viewed = makeIndex(quantization)
  viewed.view(path)
  let inPlace = "yes"
  try {
    viewed.add(BigUint64Array.of(base - 1n), all.slice(0, DIMS), 1)
  } catch (error) {
    inPlace = `no: ${String((error as Error).message).slice(0, 80)}`
  }
  const add = addRows(database)
  const sqliteInsert = timed(() => {
    database.exec("BEGIN")
    for (let i = 0; i < count; i++)
      add(
        base + BigInt(i),
        meta[i * 3 + 1] as bigint,
        meta[i * 3 + 2] as bigint,
        all.subarray((n - 1 - i) * DIMS, (n - i) * DIMS),
      )
    database.exec("COMMIT")
  }).ms
  const index = makeIndex(quantization)
  const load = timed(() => index.load(path)).ms
  const keys = BigUint64Array.from({ length: count }, (_, i) => base + BigInt(i))
  const vectors = new Float32Array(count * DIMS)
  for (let i = 0; i < count; i++) vectors.set(all.subarray((n - 1 - i) * DIMS, (n - i) * DIMS), i * DIMS)
  const insert = timed(() => index.add(keys, vectors, 1)).ms
  const saveAfterInsert = timed(() => saveAtomically(index, `${path}.upkeep`)).ms
  const sizeAfterInsert = statSync(`${path}.upkeep`).size
  const remove = timed(() => index.remove(keys)).ms
  const save = timed(() => saveAtomically(index, `${path}.upkeep`)).ms
  const sizeAfterDelete = statSync(`${path}.upkeep`).size
  const reloaded = makeIndex(quantization)
  reloaded.view(`${path}.upkeep`)
  const sizeReported = reloaded.size()
  unlinkSync(`${path}.upkeep`)
  const sqliteDelete = timed(() => {
    database.exec("BEGIN")
    const hashes = database.prepare("SELECT hash FROM meta WHERE id >= ?").all(base) as { hash: string }[]
    database.prepare("DELETE FROM meta WHERE id >= ?").run(base)
    database.prepare("DELETE FROM vectors8 WHERE id >= ?").run(base)
    const drop = database.prepare("DELETE FROM embeddings WHERE model = ? AND content_hash = ?")
    for (const { hash } of hashes) drop.run(MODEL, hash)
    database.exec("COMMIT")
  }).ms
  database.close()
  process.stdout.write(
    `${JSON.stringify({ family: `hybrid-${quantization}`, count, inPlace, sqliteInsert, sqliteDelete, load, insert, saveAfterInsert, remove, save, bytes: statSync(path).size, sizeAfterInsert, sizeAfterDelete, sizeReported })}\n`,
  )
}

// A file older than the store: it records the last key it holds; the store's rows after that key are read and
// added, and the file is written again. Deleted rows need nothing here: every candidate is checked against SQLite.
const catchup = (sqlite: string, path: string, quantization: string, count: number) => {
  build(sqlite, path, quantization, 8, count)
  const database = new DatabaseSync(sqlite)
  const started = performance.now()
  const { through } = database.prepare("SELECT through_id AS through FROM vector_files WHERE file = ?").get(path) as {
    through: number
  }
  const index = makeIndex(quantization)
  const load = timed(() => index.load(path)).ms
  const read = timed(() => readAll(database, BigInt(through)))
  const { keys, flat, last } = read.result
  const add = timed(() => index.add(keys, flat, 8)).ms
  const save = timed(() => saveAtomically(index, path)).ms
  database
    .prepare("UPDATE vector_files SET through_id = ?, count = ?, built_at = ? WHERE file = ?")
    .run(last, index.size(), Date.now(), path)
  database.close()
  process.stdout.write(
    `${JSON.stringify({ family: `hybrid-${quantization}`, behind: keys.length, load, readMs: read.ms, add, save, totalMs: performance.now() - started })}\n`,
  )
}

const [command, ...args] = process.argv.slice(2) as string[]
if (command === "store") store(args[0] as string, args[1] as string)
else if (command === "build") build(args[0] as string, args[1] as string, args[2] as string, Number(args[3] ?? 8))
else if (command === "query")
  query(
    args[0] as string,
    args[1] as string,
    Number(args[2]),
    JSON.parse(args[3] as string) as Filter,
    Number(args[4]),
    Number(args[5]),
    Number(args[6] ?? 1),
  )
else if (command === "upkeep")
  upkeep(args[0] as string, args[1] as string, args[2] as string, args[3] as string, Number(args[4]))
else if (command === "catchup") catchup(args[0] as string, args[1] as string, args[2] as string, Number(args[3]))
else throw new Error(`unknown command ${command}`)
