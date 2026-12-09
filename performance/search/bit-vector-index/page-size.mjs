// A copy of a public benchmark store, migrated by the new build to version 91 with its bit index full, then
// VACUUMed at 4 KB and at 16 KB pages: file size and a few searches by meaning at each.
import { copyFileSync, existsSync, statSync } from "node:fs"
import { performance } from "node:perf_hooks"

// A built cli-core checkout at the branch under test.
const DIST = `${process.env.CLI_CORE}/dist`
const [source, work] = process.argv.slice(2)
for (const suffix of ["", "-wal"]) if (existsSync(source + suffix)) copyFileSync(source + suffix, work + suffix)
const { openStoreContext } = await import(`${DIST}/store/sqlite/open-store.js`)
const { fillVectorIndexes, vectorIndexOf } = await import(`${DIST}/store/sqlite/vector-index.js`)
const { nearestMessages } = await import(`${DIST}/store/sqlite/message-chunks.js`)
const MODEL = "local:embeddinggemma:768"

const context = await openStoreContext({ path: work })
const { database } = context
fillVectorIndexes(database)
const index = vectorIndexOf(database, MODEL)
const queries = database
  .prepare("SELECT vector FROM embeddings WHERE model = ? ORDER BY content_hash LIMIT 50")
  .all(MODEL)
  .map(({ vector }) => new Float32Array(vector.buffer.slice(vector.byteOffset, vector.byteOffset + vector.byteLength)))
const accounts = database.prepare("SELECT DISTINCT account_id AS id FROM chunks WHERE chunkable_type = 'message'").all()
const searchMs = () => {
  const ms = []
  for (const query of queries)
    for (const { id } of accounts) {
      const start = performance.now()
      nearestMessages(context, Number(id), { model: MODEL, limit: 10, query })
      ms.push(performance.now() - start)
    }
  return ms.sort((a, b) => a - b)[Math.floor(ms.length / 2)]
}
const at = (pageSize) => {
  database.exec("PRAGMA wal_checkpoint(TRUNCATE); PRAGMA journal_mode = DELETE")
  database.exec(`PRAGMA page_size = ${pageSize}`)
  const start = performance.now()
  database.exec("VACUUM")
  const vacuumMs = performance.now() - start
  database.exec("PRAGMA journal_mode = WAL")
  return {
    pageSize: Number(database.prepare("PRAGMA page_size").get().page_size),
    bytes: statSync(work).size,
    vacuumMs: Math.round(vacuumMs),
    searchMedianMs: searchMs(),
  }
}
process.stdout.write(
  `${JSON.stringify({ index, accounts: accounts.length, results: [at(4096), at(16384)] }, null, 1)}\n`,
)
database.close()
