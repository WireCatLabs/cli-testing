// The int8 vector index of cli-core (store version 95) through its own store code, on synthetic vectors: recall@10
// of `nearestMessages` against the exact answer, warm time against the float index it replaces, index size and the
// time to fill it from the stored vectors.
//
//   CLI_CORE=/path/to/cli-core node bench.mjs <out.json> <topics|uniform> <vectors> <dims> [<dims>...]
//
// CLI_CORE is a cli-core checkout at the branch under test, built (`pnpm build`). Vectors: unit vectors around
// `vectors / 50` random centres, each moved by Gaussian noise so its centre is about 0.75 cosine away, the way texts
// on one topic sit near each other; queries come from the same generator. `uniform`: unit vectors in random
// directions, with no structure at all, so the nearest ten are barely nearer than the rest: the worst case for an
// index that rounds. All in one partition (one account, one
// kind, one chat): the hardest case, since vec0 ranks within a partition. Nothing here reads a real store.
import { mkdtempSync, rmSync, statSync, writeFileSync } from "node:fs"
import { cpus, platform, release, tmpdir, totalmem } from "node:os"
import { join } from "node:path"
import { performance } from "node:perf_hooks"

const DIST = `${process.env.CLI_CORE}/dist`
const { openStoreContext } = await import(`${DIST}/store/sqlite/open-store.js`)
const { nearestMessages } = await import(`${DIST}/store/sqlite/message-chunks.js`)
const { saveVectors } = await import(`${DIST}/store/sqlite/vectors.js`)
const { createRedoTrigger, fillVectorIndexes, RESCORE_DEPTH, vectorIndexOf } = await import(
  `${DIST}/store/sqlite/vector-index.js`
)

const [out, shape, countArg, ...dimsArgs] = process.argv.slice(2)
if (!out || !["topics", "uniform"].includes(shape) || !countArg || dimsArgs.length === 0)
  throw new Error("usage: bench.mjs <out.json> <topics|uniform> <vectors> <dims>...")
const DEPTHS = [100, 200, 400, 1000]
const COUNT = Number(countArg)
const QUERIES = 50
const TOP = 10

let seed = 20261211
const rand = () => {
  seed = (seed * 1_664_525 + 1_013_904_223) >>> 0
  return seed / 4_294_967_296
}
const gauss = () => Math.sqrt(-2 * Math.log(rand() + 1e-12)) * Math.cos(2 * Math.PI * rand())
const unit = (vector) => {
  let sum = 0
  for (const value of vector) sum += value * value
  const length = Math.sqrt(sum)
  return vector.map((value) => value / length)
}
const dot = (a, b) => {
  let sum = 0
  for (let n = 0; n < a.length; n++) sum += a[n] * b[n]
  return sum
}
const median = (values) => values.toSorted((a, b) => a - b)[Math.floor(values.length / 2)] ?? 0

const generator = (dims) => {
  if (shape === "uniform") return () => unit(Float32Array.from({ length: dims }, gauss))
  const centres = Array.from({ length: Math.max(8, Math.round(COUNT / 50)) }, () =>
    unit(Float32Array.from({ length: dims }, gauss)),
  )
  // Noise of this length puts a vector about 0.75 cosine from its centre.
  const spread = 0.88 / Math.sqrt(dims)
  return () => {
    const centre = centres[Math.floor(rand() * centres.length)]
    return unit(centre.map((value) => value + gauss() * spread))
  }
}

const tableBytes = (database, prefix) =>
  Number(
    database
      .prepare("SELECT coalesce(sum(pgsize), 0) AS bytes FROM dbstat WHERE name = ? OR name GLOB ?")
      .get(prefix, `${prefix}_*`)?.bytes,
  )

const measure = async (dims) => {
  const folder = mkdtempSync(join(tmpdir(), "int8-index-"))
  const path = join(folder, "wirecat.db")
  const model = `local:synthetic:${dims}`
  const next = generator(dims)
  const vectors = Array.from({ length: COUNT }, next)
  const queries = Array.from({ length: QUERIES }, next)
  const context = await openStoreContext({ path, now: () => 1000 })
  const { database } = context
  const id = (sql, ...values) => Number(database.prepare(sql).get(...values)?.id)
  database.exec("BEGIN")
  const account = id(
    "INSERT INTO accounts (provider, external_id, created_at, updated_at) VALUES ('bench', 'a', 1, 1) RETURNING id",
  )
  const chat = id(
    "INSERT INTO chats (account_id, external_id, kind, searchable, created_at, updated_at) VALUES (?, 'c', 'group', 1, 1, 1) RETURNING id",
    account,
  )
  const message = database.prepare(
    "INSERT INTO messages (chat_id, account_id, external_id, sent_at, text, source, created_at, updated_at) VALUES (?, ?, ?, ?, 'x', 'bench', 1, 1) RETURNING id",
  )
  const chunk = database.prepare(
    "INSERT INTO chunks (chunkable_type, chunkable_id, position, start_offset, end_offset, content_hash, account_id, occurred_at, created_at, updated_at) VALUES ('message', ?, 0, 0, 1, ?, ?, ?, 1, 1)",
  )
  const messageIds = []
  for (let n = 0; n < COUNT; n++) {
    const row = message.get(chat, account, `m${n}`, n)
    messageIds.push(`m${n}`)
    chunk.run(Number(row.id), `h${n}`, account, n)
  }
  database.exec("COMMIT")
  const started = performance.now()
  for (let from = 0; from < COUNT; from += 5_000)
    saveVectors(
      context,
      model,
      dims,
      vectors.slice(from, from + 5_000).map((vector, n) => ({ hash: `h${from + n}`, vector })),
    )
  const saveMs = performance.now() - started

  const exact = queries.map((query) =>
    vectors
      .map((vector, n) => [n, dot(query, vector)])
      .sort((a, b) => b[1] - a[1])
      .slice(0, TOP)
      .map(([n]) => messageIds[n]),
  )
  const run = () => {
    const found = []
    const times = []
    for (const [n, query] of queries.entries()) {
      const at = performance.now()
      found[n] = nearestMessages(context, account, { model, limit: TOP, query }).map(({ messageId }) => messageId)
      times.push(performance.now() - at)
    }
    const kept = found.reduce((sum, ids, n) => sum + ids.filter((one) => exact[n].includes(one)).length, 0)
    return { recall: kept / (QUERIES * TOP), warmMedianMs: median(times) }
  }

  if (vectorIndexOf(database, model)?.format !== "int8") throw new Error("expected an int8 index")
  // Recall by depth: vec0's int8 candidates, scored again by the full vectors, as `searchIndex` does.
  const knn = database.prepare(
    "SELECT rowid AS id FROM vector_index_int8_1 WHERE embedding MATCH vec_quantize_int8(?, 'unit') AND k = ? AND kind = 'message' AND account = ?",
  )
  const chunkIndex = new Map(
    database
      .prepare("SELECT id, content_hash AS hash FROM chunks")
      .all()
      .map(({ id, hash }) => [Number(id), Number(String(hash).slice(1))]),
  )
  const byDepth = Object.fromEntries(
    DEPTHS.map((depth) => {
      let kept = 0
      for (const [q, query] of queries.entries()) {
        const candidates = knn
          .all(new Uint8Array(query.buffer), BigInt(depth), BigInt(account))
          .map(({ id }) => chunkIndex.get(Number(id)))
        const best = candidates
          .map((n) => [n, dot(query, vectors[n])])
          .sort((a, b) => b[1] - a[1])
          .slice(0, TOP)
          .map(([n]) => messageIds[n])
        kept += best.filter((one) => exact[q].includes(one)).length
      }
      return [depth, kept / (QUERIES * TOP)]
    }),
  )
  run()
  const int8 = { ...run(), byDepth, indexBytes: tableBytes(database, "vector_index_int8_1") }

  // Fill time: the same index emptied and filled again from `embeddings`, as a store from before 95 is.
  database.exec("UPDATE vector_indexes SET building = ''; DELETE FROM vector_index_int8_1")
  const fillAt = performance.now()
  fillVectorIndexes(database)
  int8.fillMs = performance.now() - fillAt

  // The float index of a build before 95, searched while its int8 twin fills.
  createRedoTrigger(database, "vector_index_1", model, dims)
  database.exec(`INSERT INTO vector_index_redo (model, chunk_id) SELECT '${model}', id FROM chunks;
    DELETE FROM vector_index_redo; UPDATE vector_indexes SET format = 'float', ready = 1, building = ''`)
  run()
  const float = { ...run(), indexBytes: tableBytes(database, "vector_index_1") }
  // The end of a migration: the int8 table full, the float rows dropped in a write of their own.
  database.exec(
    "UPDATE vector_indexes SET building = (SELECT max(content_hash) FROM embeddings), format = 'float', ready = 1",
  )
  const dropAt = performance.now()
  fillVectorIndexes(database)
  float.dropMs = performance.now() - dropAt
  float.bytesAfterDrop = tableBytes(database, "vector_index_1")
  const embeddingsBytes = tableBytes(database, "embeddings")
  database.close()
  const fileBytes = statSync(path).size
  rmSync(folder, { recursive: true, force: true })
  return {
    shape,
    dims,
    vectors: COUNT,
    queries: QUERIES,
    depth: RESCORE_DEPTH,
    saveMs,
    int8,
    float,
    embeddingsBytes,
    fileBytes,
  }
}

const results = []
for (const dims of dimsArgs.map(Number)) {
  const result = await measure(dims)
  results.push(result)
  process.stdout.write(`${JSON.stringify(result)}\n`)
}
writeFileSync(
  out,
  `${JSON.stringify(
    {
      machine: { cpu: cpus()[0]?.model, threads: cpus().length, memoryGb: Math.round(totalmem() / 2 ** 30) },
      os: `${platform()} ${release()}`,
      node: process.version,
      results,
    },
    null,
    1,
  )}\n`,
)
