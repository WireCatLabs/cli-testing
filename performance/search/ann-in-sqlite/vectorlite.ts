// vectorlite 0.2.0 (HNSW from hnswlib as a SQLite virtual table) on the same vectors and queries as bench.ts. Its graph
// lives in memory: the table loads it from the index file when it is made and writes it back when the connection closes.
//
//   node vectorlite.ts build <db> <index file> <data prefix>
//   node vectorlite.ts query <db> <index file> <queries.f32> <ef> <filter json> <first> <last> [passes]
//   node vectorlite.ts upkeep <db> <index file> <data prefix> <count>
//
// VECTORLITE points at vectorlite.so.

import { readFileSync } from "node:fs"
import { performance } from "node:perf_hooks"
import { DatabaseSync } from "node:sqlite"

const DIMS = 768
const TOP = 50
const extension = process.env.VECTORLITE
if (!extension) throw new Error("VECTORLITE must name vectorlite.so")

const open = (path: string, index: string, maxElements: number) => {
  const database = new DatabaseSync(path, { allowExtension: true })
  database.loadExtension(extension)
  database.exec(`CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY, chat INTEGER, at INTEGER);
    CREATE INDEX IF NOT EXISTS meta_chat_at ON meta (chat, at); CREATE INDEX IF NOT EXISTS meta_at ON meta (at)`)
  database.exec(`CREATE VIRTUAL TABLE temp.idx USING vectorlite(embedding float32[${DIMS}] cosine,
    hnsw(max_elements=${maxElements}), '${index.replaceAll("'", "''")}')`)
  return database
}

const readData = (prefix: string) => {
  const bytes = readFileSync(`${prefix}.f32`)
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const metaBytes = readFileSync(`${prefix}.meta`)
  const meta = new BigInt64Array(metaBytes.buffer, metaBytes.byteOffset, metaBytes.byteLength / 8)
  return { n: all.length / DIMS, all, meta }
}

const blob = (vector: Float32Array) => new Uint8Array(vector.buffer, vector.byteOffset, vector.byteLength)
const CAPACITY = 500_000

const [command, ...args] = process.argv.slice(2)
const [path, index] = args as [string, string]

if (command === "build") {
  const { n, all, meta } = readData(args[2] as string)
  const database = open(path, index, CAPACITY)
  const insert = database.prepare("INSERT INTO idx (rowid, embedding) VALUES (?, ?)")
  const side = database.prepare("INSERT INTO meta (id, chat, at) VALUES (?, ?, ?)")
  const started = performance.now()
  let report = started
  for (let i = 0; i < n; i++) {
    side.run(meta[i * 3] as bigint, meta[i * 3 + 1] as bigint, meta[i * 3 + 2] as bigint)
    insert.run(meta[i * 3] as bigint, blob(all.subarray(i * DIMS, (i + 1) * DIMS)))
    if (performance.now() - report > 30_000) {
      report = performance.now()
      process.stderr.write(`${i}/${n} ${((report - started) / 1000).toFixed(0)} s\n`)
    }
  }
  const buildMs = performance.now() - started
  const closing = performance.now()
  database.close()
  process.stdout.write(
    `${JSON.stringify({ family: "vectorlite", n, buildMs, saveMs: performance.now() - closing, maxRssKb: process.resourceUsage().maxRSS })}\n`,
  )
} else if (command === "query") {
  const [queriesPath, ef, filterJson, first, last, passes = "1"] = args.slice(2) as string[]
  const filter = JSON.parse(filterJson as string) as { chat?: number; since?: number }
  const opened = performance.now()
  const database = open(path, index, CAPACITY)
  const openMs = performance.now() - opened
  const bytes = readFileSync(queriesPath as string)
  const queries = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  const where = [filter.chat === undefined ? "" : "chat = ?", filter.since === undefined ? "" : "at >= ?"].filter(
    Boolean,
  )
  const extra = [filter.chat, filter.since].flatMap((value) => (value === undefined ? [] : [BigInt(value)]))
  const knn = database.prepare(
    `SELECT rowid AS id FROM idx WHERE knn_search(embedding, knn_param(?, ${TOP}, ${Number(ef)}))
      ${where.length ? `AND rowid IN (SELECT id FROM meta WHERE ${where.join(" AND ")})` : ""}`,
  )
  const rows: { q: number; pass: number; ms: number; ids: number[] }[] = []
  for (let pass = 1; pass <= Number(passes); pass++)
    for (let q = Number(first); q <= Number(last); q++) {
      const started = performance.now()
      const ids = (knn.all(blob(queries.subarray(q * DIMS, (q + 1) * DIMS)), ...extra) as { id: number }[]).map(
        ({ id }) => Number(id),
      )
      rows.push({ q, pass, ms: performance.now() - started, ids })
    }
  const usage = process.resourceUsage()
  // Closing writes the whole graph back to the index file; a search must not pay for that, so the process ends here.
  process.stdout.write(`${JSON.stringify({ openMs, readBytes: usage.fsRead * 512, maxRssKb: usage.maxRSS, rows })}\n`)
  process.exit(0)
} else if (command === "upkeep") {
  const { n, all, meta } = readData(args[2] as string)
  const count = Number(args[3])
  const loaded = performance.now()
  const database = open(path, index, CAPACITY)
  const loadMs = performance.now() - loaded
  const insert = database.prepare("INSERT INTO idx (rowid, embedding) VALUES (?, ?)")
  const remove = database.prepare("DELETE FROM idx WHERE rowid = ?")
  const base = 10_000_000_000n
  let started = performance.now()
  database.exec("BEGIN")
  for (let i = 0; i < count; i++) insert.run(base + BigInt(i), blob(all.subarray((n - 1 - i) * DIMS, (n - i) * DIMS)))
  database.exec("COMMIT")
  const insertMs = performance.now() - started
  started = performance.now()
  database.exec("BEGIN")
  for (let i = 0; i < count; i++) remove.run(base + BigInt(i))
  database.exec("COMMIT")
  const deleteMs = performance.now() - started
  started = performance.now()
  database.close()
  process.stdout.write(
    `${JSON.stringify({ family: "vectorlite", count, loadMs, insertMs, deleteMs, saveMs: performance.now() - started, metaRows: Number(meta.length / 3) })}\n`,
  )
} else throw new Error(`unknown command ${command}`)
