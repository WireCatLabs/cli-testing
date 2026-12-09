// An older build (cli-core 3.20.1, store version 90) on a version 91 store: it opens it, searches by meaning (a
// scan, as the bit row's ready is 2), writes 100 vectors through the bit index's triggers, and its health check passes.
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const PATH = process.argv[2]
const core = await import("@wirecat/cli-core")
const { later, queries } = JSON.parse(readFileSync(`${PATH}.json`, "utf8"))
const store = await core.openStore({ path: PATH })
const key = { provider: "bench", account: "a" }
const found = []
for (const query of queries.slice(0, 5))
  found.push(
    (
      await store.vectors.nearestMessages(key, {
        model: "local:embeddinggemma:768",
        limit: 10,
        query: Float32Array.from(query),
      })
    ).map(({ messageId }) => messageId),
  )
await store.vectors.saveVectors(
  "local:embeddinggemma:768",
  768,
  later.map(({ hash, vector }) => ({ hash, vector: Float32Array.from(vector) })),
)
await store.close()
const health = await core.storeHealth(PATH)
const raw = new DatabaseSync(PATH, { readOnly: true })
const row = raw.prepare("SELECT ready, format, building FROM vector_indexes").get()
raw.close()
process.stdout.write(
  `${JSON.stringify({ found: found.map((ids) => ids.length), first: found[0], health, row }, null, 1)}\n`,
)
