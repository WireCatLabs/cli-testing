// New build again: the 100 vectors the older build wrote are in the bit index, and it answers as the scan does.
import { readFileSync } from "node:fs"

// A built cli-core checkout at the branch under test.
const DIST = `${process.env.CLI_CORE}/dist`
const PATH = process.argv[2]
const { openStoreContext } = await import(`${DIST}/store/sqlite/open-store.js`)
const { vectorIndexCounts } = await import(`${DIST}/store/sqlite/vector-index.js`)
const { nearestMessages } = await import(`${DIST}/store/sqlite/message-chunks.js`)
const { queries } = JSON.parse(readFileSync(`${PATH}.json`, "utf8"))
const context = await openStoreContext({ path: PATH })
const { database } = context
const account = Number(database.prepare("SELECT id FROM accounts").get().id)
const search = (query) =>
  nearestMessages(context, account, {
    model: "local:embeddinggemma:768",
    limit: 10,
    query: Float32Array.from(query),
  }).map(({ messageId }) => messageId)
const indexed = queries.slice(0, 5).map(search)
database.prepare("UPDATE vector_indexes SET building = ''").run()
const scanned = queries.slice(0, 5).map(search)
database.prepare("UPDATE vector_indexes SET building = NULL").run()
const same = indexed.filter((ids, n) => JSON.stringify(ids) === JSON.stringify(scanned[n])).length
process.stdout.write(
  `${JSON.stringify({ counts: vectorIndexCounts(database), sameAsScan: `${same}/5`, first: indexed[0] }, null, 1)}\n`,
)
database.close()
