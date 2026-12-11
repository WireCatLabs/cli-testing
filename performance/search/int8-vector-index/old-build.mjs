// An older build on a store the int8 index migrated (store version 95): the new build makes the store, the older one
// opens it, searches by meaning (a scan: the int8 row's `ready` is 2), writes vectors through the int8 index's
// triggers and runs its health check; then the new build checks the index is in step and searches it.
//
//   CLI_CORE=/path/to/cli-core OLD_CORE=/path/to/node_modules/@wirecat/cli-core node old-build.mjs <out.json>
import { mkdtempSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { DatabaseSync } from "node:sqlite"

const DIST = `${process.env.CLI_CORE}/dist`
const { openStoreContext } = await import(`${DIST}/store/sqlite/open-store.js`)
const { nearestMessages } = await import(`${DIST}/store/sqlite/message-chunks.js`)
const { saveVectors } = await import(`${DIST}/store/sqlite/vectors.js`)
const { vectorIndexCounts, vectorIndexOf } = await import(`${DIST}/store/sqlite/vector-index.js`)
const old = await import(`${process.env.OLD_CORE}/dist/bundle/index.js`)
const oldVersion = (await import(`${process.env.OLD_CORE}/package.json`, { with: { type: "json" } })).default.version

const MODEL = "local:synthetic:768"
const DIMS = 768
const out = process.argv[2]
let seed = 7
const rand = () => {
  seed = (seed * 1_664_525 + 1_013_904_223) >>> 0
  return seed / 4_294_967_296 - 0.5
}
const vector = () => {
  const values = Float32Array.from({ length: DIMS }, rand)
  const length = Math.hypot(...values)
  return values.map((value) => value / length)
}

const folder = mkdtempSync(join(tmpdir(), "int8-old-build-"))
const path = join(folder, "wirecat.db")
const context = await openStoreContext({ path })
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
for (let n = 0; n < 1_600; n++) {
  const message = id(
    "INSERT INTO messages (chat_id, account_id, external_id, sent_at, text, source, created_at, updated_at) VALUES (?, ?, ?, ?, 'x', 'bench', 1, 1) RETURNING id",
    chat,
    account,
    `m${n}`,
    n,
  )
  database
    .prepare(
      "INSERT INTO chunks (chunkable_type, chunkable_id, position, start_offset, end_offset, content_hash, account_id, occurred_at, created_at, updated_at) VALUES ('message', ?, 0, 0, 1, ?, ?, ?, 1, 1)",
    )
    .run(message, `h${n}`, account, n)
}
database.exec("COMMIT")
saveVectors(
  context,
  MODEL,
  DIMS,
  Array.from({ length: 1_500 }, (_, n) => ({ hash: `h${n}`, vector: vector() })),
)
const made = { index: vectorIndexOf(database, MODEL) }
database.close()

const queries = Array.from({ length: 5 }, vector)
const store = await old.openStore({ path })
const key = { provider: "bench", account: "a" }
await store.vectors.saveVectors(
  MODEL,
  DIMS,
  Array.from({ length: 100 }, (_, n) => ({ hash: `h${1_500 + n}`, vector: vector() })),
)
const oldFound = []
for (const query of queries)
  oldFound.push(
    (await store.vectors.nearestMessages(key, { model: MODEL, limit: 10, query })).map(({ messageId }) => messageId),
  )
await store.close()
const oldHealth = await old.storeHealth(path)
const raw = new DatabaseSync(path, { readOnly: true })
const row = raw.prepare("SELECT ready, format, building FROM vector_indexes").get()
const floatRows = raw.prepare("SELECT count(*) AS n FROM vector_index_1_rowids").get()?.n
raw.close()

const after = await openStoreContext({ path })
const counts = vectorIndexCounts(after.database)
const newFound = queries.map((query) =>
  nearestMessages(after, account, { model: MODEL, limit: 10, query }).map(({ messageId }) => messageId),
)
after.database.exec("UPDATE vector_indexes SET building = ''")
const newScan = queries.map((query) =>
  nearestMessages(after, account, { model: MODEL, limit: 10, query }).map(({ messageId }) => messageId),
)
after.database.close()
rmSync(folder, { recursive: true, force: true })

const result = {
  oldVersion,
  made,
  old: { answers: oldFound.map((ids) => ids.length), healthOk: oldHealth.ok, row: { ...row }, floatRows },
  new: {
    counts,
    sameAsOld: newFound.every((ids, n) => JSON.stringify(ids) === JSON.stringify(oldFound[n])),
    scanSameAsOld: newScan.every((ids, n) => JSON.stringify(ids) === JSON.stringify(oldFound[n])),
    keptOfScan: newFound.reduce((sum, ids, n) => sum + ids.filter((one) => newScan[n].includes(one)).length, 0),
    keptOfOld: newFound.reduce((sum, ids, n) => sum + ids.filter((one) => oldFound[n].includes(one)).length, 0),
  },
}
writeFileSync(out, `${JSON.stringify(result, null, 1)}\n`)
process.stdout.write(`${JSON.stringify(result)}\n`)
