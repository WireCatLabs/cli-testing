// cli-core's optional LanceDB vector backend (`vector_backend: lancedb`) against its default int8 SQLite index,
// through cli-core's own store code, on a synthetic store: recall@10 of `nearestMessages` against the exact answer
// under four filters, warm time, cold time in a fresh process, catch-up, build time and disk.
//
//   CLI_CORE=/path/to/cli-core node bench.mjs build <folder> <vectors> <dims>
//   CLI_CORE=... node bench.mjs warm <folder>
//   CLI_CORE=... node bench.mjs cold <folder> <queries per filter> [data-only]
//   CLI_CORE=... node bench.mjs catchup <folder> <count> [<count>...]
//   CLI_CORE=... node bench.mjs settled <folder>
//   CLI_CORE=... node bench.mjs one <folder> <lancedb|sqlite> <filter> <query>    (one cold search; used by cold)
//
// CLI_CORE is a cli-core checkout at the branch under test, built (`pnpm build`), whose node_modules hold
// @lancedb/lancedb (its devDependency). Vectors: unit vectors around `vectors / 50` random centres, as texts on one
// topic sit near each other; queries come from the same generator. One account, 200 chats, a year of messages with a
// third in the last 30 days. Nothing here reads a real store.
import { spawnSync } from "node:child_process"
import { mkdirSync, readdirSync, readFileSync, realpathSync, statSync, writeFileSync } from "node:fs"
import { cpus, platform, release, totalmem } from "node:os"
import { dirname, join } from "node:path"
import { performance } from "node:perf_hooks"
import { fileURLToPath } from "node:url"

const CORE = process.env.CLI_CORE
if (!CORE) throw new Error("CLI_CORE must name a built cli-core checkout")
const DIST = `${CORE}/dist`
const { openStoreContext } = await import(`${DIST}/store/sqlite/open-store.js`)
const { nearestMessages } = await import(`${DIST}/store/sqlite/message-chunks.js`)
const { saveVectors } = await import(`${DIST}/store/sqlite/vectors.js`)
const { lanceOf, detachLance, lanceRoot } = await import(`${DIST}/store/lance/lance-vectors.js`)

const HERE = dirname(fileURLToPath(import.meta.url))
const QUERIES = 40
const TOP = 10
const CHATS = 200
const DAY = 86_400_000
const END = Date.UTC(2026, 11, 1)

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
const bytesOf = (path) => {
  try {
    const stat = statSync(path)
    if (!stat.isDirectory()) return stat.size
    return readdirSync(path).reduce((sum, name) => sum + bytesOf(join(path, name)), 0)
  } catch {
    return 0
  }
}
const generator = (dims, count) => {
  const centres = Array.from({ length: Math.max(8, Math.round(count / 50)) }, () =>
    unit(Float32Array.from({ length: dims }, gauss)),
  )
  const spread = 0.88 / Math.sqrt(dims)
  return () => {
    const centre = centres[Math.floor(rand() * centres.length)]
    return unit(centre.map((value) => value + gauss() * spread))
  }
}

/** Chat 0 holds about 9 % of the messages (the big group), chat 1 about 1 %, the rest evenly. */
const chatOf = () => {
  const r = rand()
  return r < 0.09 ? 0 : r < 0.1 ? 1 : 2 + Math.floor(rand() * (CHATS - 2))
}
const timeOf = () => (rand() < 1 / 3 ? END - rand() * 30 * DAY : END - 30 * DAY - rand() * 335 * DAY)

const FILTERS = {
  none: () => true,
  broad: (m) => m.at >= END - 30 * DAY,
  selective: (m) => m.chat === 1 && m.at >= END - 30 * DAY,
  medium: (m) => m.chat === 0,
}
const filterArgs = (name, chatKeys) =>
  ({
    none: {},
    broad: { since: END - 30 * DAY },
    selective: { chatKey: chatKeys[1], since: END - 30 * DAY },
    medium: { chatKey: chatKeys[0] },
  })[name]

const storeOf = (folder) => join(folder, "wirecat.db")
const metaOf = (folder) => JSON.parse(readFileSync(join(folder, "meta.json"), "utf8"))
const queriesOf = (folder, dims) => {
  const bytes = readFileSync(join(folder, "queries.f32"))
  const all = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4)
  return Array.from({ length: all.length / dims }, (_, n) => all.slice(n * dims, (n + 1) * dims))
}
const environment = () => ({
  node: process.version,
  platform: `${platform()} ${release()}`,
  cpu: cpus()[0]?.model,
  cores: cpus().length,
  memoryGb: Math.round(totalmem() / 1024 ** 3),
})

const build = async (folder, count, dims) => {
  mkdirSync(folder, { recursive: true })
  writeFileSync(join(folder, "config.json"), JSON.stringify({ vector_backend: "lancedb" }))
  const model = `local:synthetic:${dims}`
  const next = generator(dims, count)
  const context = await openStoreContext({ path: storeOf(folder), now: () => 1000, warn: () => {} })
  const { database } = context
  const id = (sql, ...values) => Number(database.prepare(sql).get(...values)?.id)
  database.exec("BEGIN")
  const account = id(
    "INSERT INTO accounts (provider, external_id, created_at, updated_at) VALUES ('bench', 'a', 1, 1) RETURNING id",
  )
  const chatKeys = Array.from({ length: CHATS }, (_, n) =>
    id(
      "INSERT INTO chats (account_id, external_id, kind, searchable, created_at, updated_at) VALUES (?, ?, 'group', 1, 1, 1) RETURNING id",
      account,
      `c${n}`,
    ),
  )
  database.exec("COMMIT")
  const message = database.prepare(
    "INSERT INTO messages (chat_id, account_id, external_id, sent_at, text, source, created_at, updated_at) VALUES (?, ?, ?, ?, 'x', 'bench', 1, 1) RETURNING id",
  )
  const chunk = database.prepare(
    "INSERT INTO chunks (chunkable_type, chunkable_id, position, start_offset, end_offset, content_hash, account_id, occurred_at, created_at, updated_at) VALUES ('message', ?, 0, 0, 1, ?, ?, ?, 1, 1)",
  )
  const queries = Array.from({ length: QUERIES }, next)
  const exactBest = Object.fromEntries(Object.keys(FILTERS).map((name) => [name, queries.map(() => [])]))
  const keep = (list, n, score) => {
    if (list.length < TOP) list.push([n, score])
    else if (score > list[TOP - 1][1]) list[TOP - 1] = [n, score]
    else return
    list.sort((a, b) => b[1] - a[1])
  }
  const saveAt = performance.now()
  const STEP = 10_000
  for (let from = 0; from < count; from += STEP) {
    const batch = []
    database.exec("BEGIN")
    for (let n = from; n < Math.min(count, from + STEP); n++) {
      const m = { chat: chatOf(), at: Math.round(timeOf()) }
      const vector = next()
      const row = message.get(chatKeys[m.chat], account, `m${n}`, m.at)
      chunk.run(Number(row.id), `h${n}`, account, m.at)
      batch.push({ hash: `h${n}`, vector })
      for (const [name, test] of Object.entries(FILTERS))
        if (test(m)) for (const [q, query] of queries.entries()) keep(exactBest[name][q], n, dot(query, vector))
    }
    database.exec("COMMIT")
    saveVectors(context, model, dims, batch)
  }
  const saveMs = performance.now() - saveAt
  const exact = Object.fromEntries(
    Object.entries(exactBest).map(([name, lists]) => [name, lists.map((list) => list.map(([n]) => `m${n}`))]),
  )
  const lance = lanceOf(database)
  const steps = []
  const buildAt = performance.now()
  await lance.build({ progress: (line) => steps.push({ ms: Math.round(performance.now() - buildAt), line }) })
  const buildMs = performance.now() - buildAt
  const status = await lance.status()
  await detachLance(database)
  const storeBytes = bytesOf(storeOf(folder))
  const counts = Object.fromEntries(
    Object.entries(FILTERS).map(([name]) => [
      name,
      Number(
        database
          .prepare(
            `SELECT count(*) AS n FROM messages WHERE 1 ${name === "broad" || name === "selective" ? "AND sent_at >= ?" : ""} ${name === "selective" || name === "medium" ? "AND chat_id = ?" : ""}`,
          )
          .get(
            ...(name === "broad" || name === "selective" ? [END - 30 * DAY] : []),
            ...(name === "selective" ? [chatKeys[1]] : name === "medium" ? [chatKeys[0]] : []),
          )?.n,
      ),
    ]),
  )
  database.close()
  writeFileSync(join(folder, "queries.f32"), Buffer.concat(queries.map((q) => Buffer.from(q.buffer))))
  const meta = { model, dims, count, account, chatKeys, exact, counts }
  writeFileSync(join(folder, "meta.json"), JSON.stringify(meta))
  return {
    step: "build",
    environment: environment(),
    vectors: count,
    dims,
    filterRows: counts,
    saveMs: Math.round(saveMs),
    buildMs: Math.round(buildMs),
    buildSteps: steps,
    status,
    bytes: { store: storeBytes, lance: bytesOf(lanceRoot(storeOf(folder))) },
  }
}

const recallOf = (found, exact) =>
  found.reduce((sum, ids, q) => sum + ids.filter((one) => exact[q].includes(one)).length, 0) / (found.length * TOP)

const warm = async (folder) => {
  const meta = metaOf(folder)
  const queries = queriesOf(folder, meta.dims)
  const context = await openStoreContext({ path: storeOf(folder), readOnly: true, warn: () => {} })
  const lance = lanceOf(context.database)
  const results = {}
  for (const backend of ["lancedb", "sqlite"]) {
    if (backend === "sqlite") await detachLance(context.database)
    results[backend] = {}
    for (const name of Object.keys(FILTERS)) {
      const run = async () => {
        const found = []
        const times = []
        for (const query of queries) {
          const at = performance.now()
          const hits = await nearestMessages(context, meta.account, {
            model: meta.model,
            limit: TOP,
            query,
            ...filterArgs(name, meta.chatKeys),
          })
          times.push(performance.now() - at)
          found.push(hits.map(({ messageId }) => messageId))
        }
        return { found, times }
      }
      await run()
      const { found, times } = await run()
      results[backend][name] = { recall: recallOf(found, meta.exact[name]), warmMedianMs: +median(times).toFixed(1) }
    }
  }
  if (!lance) throw new Error("LanceDB was not attached")
  context.database.close()
  return { step: "warm", results }
}

const native = () => {
  const lance = realpathSync(join(CORE, "node_modules/@lancedb/lancedb"))
  const platformDir = join(dirname(lance), "lancedb-linux-x64-gnu")
  return [lance, platformDir, join(dirname(dirname(lance)), "apache-arrow")]
}

const one = async (folder, backend, name, q) => {
  const startedAt = performance.now()
  const meta = metaOf(folder)
  const query = queriesOf(folder, meta.dims)[Number(q)]
  const context = await openStoreContext({ path: storeOf(folder), readOnly: true, warn: () => {} })
  if (backend === "sqlite") await detachLance(context.database)
  const openMs = performance.now() - startedAt
  const at = performance.now()
  const hits = await nearestMessages(context, meta.account, {
    model: meta.model,
    limit: TOP,
    query,
    ...filterArgs(name, meta.chatKeys),
  })
  const searchMs = performance.now() - at
  await detachLance(context.database)
  context.database.close()
  process.stdout.write(
    JSON.stringify({
      openMs,
      searchMs,
      ids: hits.map(({ messageId }) => messageId),
      readMb: (process.resourceUsage().fsRead * 512) / 1e6,
    }),
  )
}

/** `library` false keeps LanceDB's 240 MB of code in the page cache, as on a machine that ran it recently. */
const cold = async (folder, perFilter, library = true) => {
  const meta = metaOf(folder)
  const results = {}
  for (const backend of ["lancedb", "sqlite"]) {
    results[backend] = {}
    const files = [
      storeOf(folder),
      `${storeOf(folder)}-wal`,
      ...(backend === "lancedb" ? [lanceRoot(storeOf(folder)), ...(library ? native() : [])] : []),
    ]
    for (const name of Object.keys(FILTERS)) {
      const walls = []
      const searches = []
      const reads = []
      const found = []
      for (let q = 0; q < perFilter; q++) {
        spawnSync("python3", ["-I", join(HERE, "drop.py"), ...files], { stdio: "inherit" })
        const at = performance.now()
        const child = spawnSync(
          process.execPath,
          [fileURLToPath(import.meta.url), "one", folder, backend, name, String(q)],
          {
            encoding: "utf8",
            env: process.env,
          },
        )
        walls.push(performance.now() - at)
        if (child.status !== 0) throw new Error(child.stderr)
        const answer = JSON.parse(child.stdout)
        searches.push(answer.searchMs)
        reads.push(answer.readMb)
        found.push(answer.ids)
      }
      results[backend][name] = {
        processMedianMs: Math.round(median(walls)),
        searchMedianMs: Math.round(median(searches)),
        readMedianMb: +median(reads).toFixed(1),
        recall: recallOf(found, meta.exact[name].slice(0, perFilter)),
      }
    }
  }
  return {
    step: "cold",
    libraryDropped: library,
    queriesPerFilter: perFilter,
    load: readFileSync("/proc/loadavg", "utf8").trim(),
    results,
  }
}

const catchup = async (folder, counts) => {
  const meta = metaOf(folder)
  const next = generator(meta.dims, meta.count)
  const context = await openStoreContext({ path: storeOf(folder), now: () => 1000, warn: () => {} })
  const { database } = context
  const lance = lanceOf(database)
  const message = database.prepare(
    "INSERT INTO messages (chat_id, account_id, external_id, sent_at, text, source, created_at, updated_at) VALUES (?, ?, ?, ?, 'x', 'bench', 1, 1) RETURNING id",
  )
  const chunk = database.prepare(
    "INSERT INTO chunks (chunkable_type, chunkable_id, position, start_offset, end_offset, content_hash, account_id, occurred_at, created_at, updated_at) VALUES ('message', ?, 0, 0, 1, ?, ?, ?, 1, 1)",
  )
  const rows = []
  // Deleting a chunk keeps its message, so each run needs ids of its own.
  const tag = `late${Date.now().toString(36)}-`
  for (const [round, count] of counts.entries()) {
    const batch = []
    const insertAt = performance.now()
    database.exec("BEGIN")
    for (let n = 0; n < count; n++) {
      const at = END - Math.round(rand() * DAY)
      const row = message.get(meta.chatKeys[chatOf()], meta.account, `${tag}${round}-${n}`, at)
      chunk.run(Number(row.id), `${tag}${round}-${n}`, meta.account, at)
      batch.push({ hash: `${tag}${round}-${n}`, vector: next() })
    }
    database.exec("COMMIT")
    saveVectors(context, meta.model, meta.dims, batch)
    const insertMs = performance.now() - insertAt
    const journal = Number(database.prepare("SELECT count(*) AS n FROM vector_index_journal").get()?.n)
    const at = performance.now()
    const done = await lance.catchUp()
    const catchUpMs = performance.now() - at
    const deleteAt = performance.now()
    database.prepare("DELETE FROM chunks WHERE content_hash LIKE ?").run(`${tag}${round}-%`)
    const deleteMs = performance.now() - deleteAt
    const after = performance.now()
    const deleted = await lance.catchUp()
    rows.push({
      added: count,
      journalEntries: journal,
      insertAndEmbedMs: Math.round(insertMs),
      catchUpMs: Math.round(catchUpMs),
      done,
      deleteMs: Math.round(deleteMs),
      catchUpDeleteMs: Math.round(performance.now() - after),
      deletedDone: deleted,
      lanceBytes: bytesOf(lanceRoot(storeOf(folder))),
    })
  }
  await detachLance(database)
  database.close()
  return { step: "catchup", rows }
}

// cli-core keeps replaced versions for 10 minutes so a search that opened one can finish; this is the size after.
const settled = async (folder) => {
  const lancedb = await import(realpathSync(join(CORE, "node_modules/@lancedb/lancedb/dist/index.js")))
  const root = lanceRoot(storeOf(folder))
  const before = bytesOf(root)
  for (const model of readdirSync(root)) {
    if (model.endsWith(".lock")) continue
    const table = await (await lancedb.connect(join(root, model))).openTable("vectors")
    await table.optimize({ cleanupOlderThan: new Date() })
  }
  return { step: "settled", bytesBefore: before, bytesAfter: bytesOf(root) }
}

const [step, folder, ...rest] = process.argv.slice(2)
const answer =
  step === "build"
    ? await build(folder, Number(rest[0]), Number(rest[1]))
    : step === "warm"
      ? await warm(folder)
      : step === "cold"
        ? await cold(folder, Number(rest[0] ?? 10), rest[1] !== "data-only")
        : step === "catchup"
          ? await catchup(folder, rest.map(Number))
          : step === "settled"
            ? await settled(folder)
            : step === "one"
              ? await one(folder, rest[0], rest[1], rest[2])
              : (() => {
                  throw new Error(`unknown step ${step}`)
                })()
if (answer) process.stdout.write(`${JSON.stringify(answer, null, 2)}\n`)
