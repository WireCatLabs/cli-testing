// How cli-core asks LanceDB (`vector_backend: lancedb`): refine factor, widening, empty partitions and cleanup, on a
// synthetic store shaped like a `search all` on the owner's store (83 vector queries, 46 of them on a kind and account
// with no rows). Compares a cli-core build before and after the change, and both against the int8 SQLite index.
//
//   CLI_CORE=/path/to/cli-core node bench.mjs build <folder> [scale]       store + LanceDB folder, sizes and versions
//   CLI_CORE=... node bench.mjs rebuild <folder>                            the LanceDB folder again (after a journal change)
//   CLI_CORE=... node bench.mjs upkeep <folder>                             one upkeep (catch-up), sizes and versions after
//   CLI_CORE=... node bench.mjs grid <folder>                               recall and full-vector reads per refine policy
//   CLI_CORE=... node bench.mjs cold <folder> <queries> <label>             the replay, cold, LanceDB and int8, in fresh processes
//   CLI_CORE=... node bench.mjs one <folder> <lancedb|sqlite> <query>       one replay in this process (used by cold)
//
// CLI_CORE is a built cli-core checkout (`pnpm build`) whose node_modules hold @lancedb/lancedb. Nothing here reads a
// real store.
import { spawnSync } from "node:child_process"
import { mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs"
import { cpus, platform, release, totalmem } from "node:os"
import { dirname, join } from "node:path"
import { performance } from "node:perf_hooks"
import { fileURLToPath } from "node:url"

const CORE = process.env.CLI_CORE
if (!CORE) throw new Error("CLI_CORE must name a built cli-core checkout")
const DIST = `${CORE}/dist`
const { openStoreContext } = await import(`${DIST}/store/sqlite/open-store.js`)
const { saveVectors } = await import(`${DIST}/store/sqlite/vectors.js`)
const { lanceOf, detachLance, lanceRoot } = await import(`${DIST}/store/lance/lance-vectors.js`)
const { searchVectors, searchPartitions } = await import(`${DIST}/store/sqlite/vector-search.js`)
const { searchIndex } = await import(`${DIST}/store/sqlite/vector-index.js`)

const HERE = dirname(fileURLToPath(import.meta.url))
const DIMS = 768
const MODEL = `local:synthetic:${DIMS}`
const QUERIES = 10

let seed = 20261215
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
const bytesOf = (path) => {
  try {
    const stat = statSync(path)
    if (!stat.isDirectory()) return stat.size
    return readdirSync(path).reduce((sum, name) => sum + bytesOf(join(path, name)), 0)
  } catch {
    return 0
  }
}
const readBytes = () => Number(/read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))?.[1] ?? 0)

/**
 * The partitions a `search all` asks, as on the owner's store (audit of 2026-12-15, section 2): lane, kind, account,
 * result limit and rows. Rows 0 is a kind and account with nothing in it. Memories go through `searchPartitions`
 * over every account and 0, with rows in account 0 only.
 */
const ACCOUNTS = 37
const LANES = [
  ...[110_000, 30_000, 20_000, 15_000, 10_000, 5_000, 2_000].map((rows, n) => [
    "messages",
    "message",
    1 + n,
    100,
    rows,
  ]),
  ...[8, 9, 10, 11, 12].flatMap((account) => [
    ["mail", "email_thread", account, 200, 6_000],
    ["mail", "attachment", account, 200, account >= 11 ? 0 : 1_000],
    ["mail", "email_enrichment", account, 200, account === 12 ? 0 : 2_000],
  ]),
  ...[13, 14, 15, 16].flatMap((account) => [
    ["notes", "note", account, 50, 2_000],
    ["notes", "document", account, 50, account === 16 ? 0 : 1_500],
  ]),
  ...[17, 18, 19, 20].map((account) => ["events", "event", account, 50, account === 20 ? 0 : 1_000]),
  ...[21, 22, 23, 24, 25].map((account) => ["meetings", "meeting", account, 30, account >= 24 ? 0 : 500]),
  ["business", "business", 26, 30, 500],
  ["business", "business", 27, 30, 500],
  ["tracker", "tracker", 28, 60, 500],
  ["tracker", "tracker", 29, 60, 0],
  ["people", "person", 30, 30, 500],
  ["tasks", "task", 31, 30, 0],
]
const MEMORY = { kind: "memory", account: 0, limit: 50, rows: 1_000 }

const storeOf = (folder) => join(folder, "wirecat.db")
const environment = () => ({
  node: process.version,
  platform: `${platform()} ${release()}`,
  cpu: cpus()[0]?.model,
  cores: cpus().length,
  memoryGb: Math.round(totalmem() / 1024 ** 3),
})
/**
 * The config always chooses LanceDB: choosing sqlite drops the journal, and the folder must then be rebuilt. The int8
 * runs detach LanceDB instead, which is the path a search takes whenever LanceDB cannot answer.
 */
const open = async (folder, backend) => {
  writeFileSync(join(folder, "config.json"), JSON.stringify({ vector_backend: "lancedb" }))
  const context = await openStoreContext({ path: storeOf(folder), now: () => 1000, warn: () => {} })
  if (backend === "sqlite") await detachLance(context.database)
  return context
}
const lanceFolderBytes = (folder) => bytesOf(lanceRoot(storeOf(folder)))
const versionsOf = (folder) => {
  const root = lanceRoot(storeOf(folder))
  return readdirSync(root, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => {
      try {
        return readdirSync(join(root, entry.name, "vectors.lance", "_versions")).filter((name) =>
          name.endsWith(".manifest"),
        ).length
      } catch {
        return 0
      }
    })
    .reduce((sum, n) => sum + n, 0)
}

const build = async (folder, scale) => {
  mkdirSync(folder, { recursive: true })
  const groups = [...LANES.map(([, kind, account, , rows]) => ({ kind, account, rows })), MEMORY]
    .filter(({ rows }) => rows > 0)
    .map((group) => ({ ...group, rows: Math.round(group.rows * scale) }))
  const total = groups.reduce((sum, { rows }) => sum + rows, 0)
  const centres = Array.from({ length: Math.round(total / 50) }, () => unit(Float32Array.from({ length: DIMS }, gauss)))
  const spread = 0.88 / Math.sqrt(DIMS)
  const next = () => {
    const centre = centres[Math.floor(rand() * centres.length)]
    return unit(centre.map((value) => value + gauss() * spread))
  }
  const context = await open(folder, "lancedb")
  const { database } = context
  database.exec("BEGIN")
  for (let n = 1; n <= ACCOUNTS; n++)
    database
      .prepare("INSERT INTO accounts (provider, external_id, created_at, updated_at) VALUES ('bench', ?, 1, 1)")
      .run(`a${n}`)
  database.exec("COMMIT")
  const chunk = database.prepare(
    "INSERT INTO chunks (chunkable_type, chunkable_id, position, start_offset, end_offset, content_hash, account_id, occurred_at, created_at, updated_at) VALUES (?, ?, 0, 0, 1, ?, ?, ?, 1, 1)",
  )
  const started = performance.now()
  let made = 0
  const seen = new Set()
  for (const { kind, account, rows } of groups) {
    for (let from = 0; from < rows; from += 10_000) {
      const batch = []
      database.exec("BEGIN")
      for (let n = from; n < Math.min(rows, from + 10_000); n++) {
        // One text in 20 is shared by ten chunks, as a forwarded message or a signature is.
        const shared = rand() < 0.05
        const hash = shared ? `${kind}-${account}-s${Math.floor(n / 10)}` : `${kind}-${account}-${n}`
        chunk.run(kind, made++, hash, account === 0 ? null : account, 1_000_000 + n)
        if (!seen.has(hash)) batch.push({ hash, vector: next() })
        seen.add(hash)
      }
      database.exec("COMMIT")
      saveVectors(context, MODEL, DIMS, batch)
    }
  }
  const saved = performance.now() - started
  const queries = Array.from({ length: QUERIES }, (_, n) =>
    n % 2 === 0 ? next() : unit(next().map((v, i) => v + next()[i])),
  )
  writeFileSync(join(folder, "queries.f32"), Buffer.from(new Float32Array(queries.flatMap((q) => [...q])).buffer))
  const lanceAt = performance.now()
  await lanceOf(database).build()
  const built = performance.now() - lanceAt
  const result = {
    rows: total,
    saveSeconds: saved / 1000,
    lanceBuildSeconds: built / 1000,
    storeBytes: bytesOf(storeOf(folder)),
    lanceBytes: lanceFolderBytes(folder),
    lanceVersions: versionsOf(folder),
    status: await lanceOf(database).status(),
    environment: environment(),
  }
  await detachLance(database)
  database.close()
  return result
}

const upkeep = async (folder) => {
  const before = { lanceBytes: lanceFolderBytes(folder), lanceVersions: versionsOf(folder) }
  const context = await open(folder, "lancedb")
  const at = performance.now()
  await lanceOf(context.database).catchUp()
  const seconds = (performance.now() - at) / 1000
  await detachLance(context.database)
  context.database.close()
  return { before, after: { lanceBytes: lanceFolderBytes(folder), lanceVersions: versionsOf(folder) }, seconds }
}

const queriesOf = (folder) => {
  const bytes = readFileSync(join(folder, "queries.f32"))
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  return Array.from({ length: all.length / DIMS }, (_, n) => all.slice(n * DIMS, (n + 1) * DIMS))
}

/** A lane's own SQL on the candidates: their full vectors from `embeddings`, scored, one result per text. */
const survivorsOf = (database, query, limit, keep = () => true) => {
  const row = database.prepare(
    `SELECT k.id, k.content_hash AS hash, v.vector FROM chunks k
      JOIN embeddings v ON v.model = '${MODEL}' AND v.content_hash = k.content_hash WHERE k.id = ?`,
  )
  return (candidates) => {
    const byHash = new Map()
    for (const { id, hash } of candidates) {
      if (!keep(id)) continue
      const found = row.get(id)
      if (!found || found.hash !== hash) continue
      const bytes = found.vector
      const vector = new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
      const score = dot(vector, query)
      const held = byHash.get(hash)
      if (!held || held.id > id) byHash.set(hash, { id, score })
    }
    const results = [...byHash.values()].sort((a, b) => b.score - a.score || a.id - b.id).slice(0, limit)
    return { results, best: results.map(({ id }) => id) }
  }
}

/** The replay of a `search all`: every lane's vector queries, one after another, as cli-core sends them. */
const replay = async (database, query) => {
  let found = 0
  for (const [, kind, account, limit] of LANES) {
    const part = await searchVectors(
      database,
      MODEL,
      { kind, account },
      query,
      limit,
      survivorsOf(database, query, limit),
    )
    found += part?.length ?? 0
  }
  const memories = await searchPartitions(
    database,
    MODEL,
    ["memory"],
    query,
    MEMORY.limit,
    survivorsOf(database, query, MEMORY.limit),
  )
  return found + (memories?.length ?? 0)
}

const one = async (folder, backend, number) => {
  const query = queriesOf(folder)[number]
  const startBytes = readBytes()
  const started = performance.now()
  const context = await open(folder, backend)
  const lance = lanceOf(context.database)
  let lanceQueries = 0
  let lanceFellBack = 0
  if (lance) {
    const knn = lance.knn.bind(lance)
    lance.knn = async (...args) => {
      lanceQueries++
      const found = await knn(...args)
      if (found === undefined) lanceFellBack++
      return found
    }
  }
  const results = await replay(context.database, query)
  const result = {
    backend,
    query: number,
    seconds: (performance.now() - started) / 1000,
    readMB: (readBytes() - startBytes) / 1e6,
    lanceQueries,
    lanceFellBack,
    results,
  }
  if (lance) await detachLance(context.database)
  context.database.close()
  return result
}

const cold = (folder, count, label) => {
  const runs = []
  for (let number = 0; number < count; number++)
    for (const backend of ["lancedb", "sqlite"]) {
      spawnSync("python3", ["-I", join(HERE, "../lancedb-backend/drop.py"), folder], { stdio: "inherit" })
      const child = spawnSync(
        process.execPath,
        [fileURLToPath(import.meta.url), "one", folder, backend, String(number)],
        {
          env: process.env,
          encoding: "utf8",
        },
      )
      if (child.status !== 0) throw new Error(child.stderr)
      runs.push(JSON.parse(child.stdout))
    }
  const summary = (backend) => {
    const of = runs.filter((run) => run.backend === backend)
    return {
      backend,
      runs: of.length,
      secondsMedian: median(of.map((run) => run.seconds)),
      readMBMedian: median(of.map((run) => run.readMB)),
      lanceQueries: median(of.map((run) => run.lanceQueries)),
      lanceFellBack: Math.max(...of.map((run) => run.lanceFellBack)),
      results: median(of.map((run) => run.results)),
    }
  }
  return { label, summary: [summary("lancedb"), summary("sqlite")], runs, environment: environment() }
}

/**
 * Recall of the exact answer among the results and full vectors LanceDB reads, per refine policy, on the biggest
 * groups. `keep` drops candidates as a lane's filters would: all kept, or one in ten (which makes the search widen).
 * The loop is `searchVectors`' own: k grows 4× from 4 × limit up to `cap` while the survivors are short; past the cap
 * the int8 SQLite index answers (`searchIndex`), as cli-core does once LanceDB gives up.
 */
const POLICIES = {
  "refine 100, k to 4096 (before)": { refine: () => 100, cap: 4096 },
  "refine 20, k to 4096 (shipped)": { refine: () => 20, cap: 4096 },
  "refine 20, k to 1600, then int8": { refine: () => 20, cap: 1600 },
  "refine 20, k to 800, then int8": { refine: () => 20, cap: 800 },
  "refine 20, pool kept": { refine: (first, k) => Math.max(4, Math.ceil((first * 20) / k)), cap: 4096 },
  "refine 20, none once widened": { refine: (first, k) => (k === first ? 20 : 0), cap: 4096 },
  "refine 10, k to 4096": { refine: () => 10, cap: 4096 },
}
const grid = async (folder) => {
  const context = await open(folder, "lancedb")
  const { database } = context
  const lance = lanceOf(database)
  const index = database.prepare("SELECT dims FROM vector_indexes WHERE model = ?").get(MODEL)
  const target = { table: "", dims: Number(index.dims), ready: true, format: "int8", model: MODEL }
  const queries = queriesOf(folder)
  const groups = [
    { kind: "message", account: 1, limit: 100 },
    { kind: "message", account: 3, limit: 100 },
    { kind: "email_thread", account: 8, limit: 200 },
    { kind: "note", account: 13, limit: 50 },
  ]
  const vectorsOf = database.prepare(
    `SELECT k.id, k.content_hash AS hash, v.vector FROM chunks k JOIN embeddings v ON v.model = '${MODEL}'
      AND v.content_hash = k.content_hash WHERE k.chunkable_type = ? AND coalesce(k.account_id, 0) = ?`,
  )
  const rows = []
  for (const group of groups) {
    const all = vectorsOf.all(group.kind, group.account).map(({ id, hash, vector }) => ({
      id: Number(id),
      hash,
      vector: new Float32Array(vector.buffer.slice(vector.byteOffset, vector.byteOffset + vector.byteLength)),
    }))
    for (const [filter, keep] of [
      ["all kept", () => true],
      ["1 in 10 kept", (id) => id % 10 === 0],
    ])
      for (const [policy, { refine: refineFor, cap }] of Object.entries(POLICIES)) {
        let contained = 0
        let top10 = 0
        let reads = 0
        let steps = 0
        let int8 = 0
        let time = 0
        for (const query of queries) {
          const exact = survivorsOf(database, query, group.limit, keep)(all).best
          const survivors = survivorsOf(database, query, group.limit, keep)
          const first = group.limit * 4
          let best = []
          const at = performance.now()
          for (let k = first; ; k = Math.min(cap, k * 4)) {
            const refine = refineFor(first, k)
            const candidates = await lance.knn(target, group, query, k, refine)
            reads += Math.min(all.length, k * Math.max(1, refine))
            steps++
            best = survivors(candidates).best
            if (candidates.length < k || best.length >= group.limit) break
            if (k === cap) {
              if (cap < 4096) {
                int8++
                best = (searchIndex(database, MODEL, group, query, group.limit, survivors) ?? []).map(({ id }) => id)
              }
              break
            }
          }
          time += performance.now() - at
          const held = new Set(best)
          contained += exact.filter((id) => held.has(id)).length / exact.length
          top10 += exact.slice(0, 10).filter((id) => held.has(id)).length / Math.min(10, exact.length)
        }
        rows.push({
          group: `${group.kind} ${group.account} (${all.length} rows, limit ${group.limit})`,
          filter,
          policy,
          containment: contained / queries.length,
          containmentTop10: top10 / queries.length,
          fullVectorsPerQuery: reads / queries.length,
          asksPerQuery: steps / queries.length,
          int8Fallbacks: int8,
          warmMsPerQuery: time / queries.length,
        })
      }
  }
  await detachLance(database)
  database.close()
  return rows
}

const [mode, folder, ...rest] = process.argv.slice(2)
const out = (value) => process.stdout.write(`${JSON.stringify(value, null, 1)}\n`)
if (mode === "build") out(await build(folder, Number(rest[0] ?? 1)))
else if (mode === "upkeep") out(await upkeep(folder))
else if (mode === "rebuild") {
  const context = await open(folder, "lancedb")
  const at = performance.now()
  await lanceOf(context.database).build()
  out({
    seconds: (performance.now() - at) / 1000,
    lanceBytes: lanceFolderBytes(folder),
    lanceVersions: versionsOf(folder),
  })
  await detachLance(context.database)
  context.database.close()
} else if (mode === "grid") out(await grid(folder))
else if (mode === "cold") out(cold(folder, Number(rest[0] ?? 3), rest[1] ?? ""))
else if (mode === "one") out(await one(folder, rest[0], Number(rest[1])))
else throw new Error(`unknown mode ${mode}`)
