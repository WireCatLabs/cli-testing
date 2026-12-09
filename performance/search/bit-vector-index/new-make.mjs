// New build: a store at version 91 with a ready bit index (1,500 vectors) and 100 chunks that have no vector yet.

import { writeFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

// A built cli-core checkout at the branch under test.
const DIST = `${process.env.CLI_CORE}/dist`
const SOURCE = process.argv[3]
const PATH = process.argv[2]
const { openStoreContext } = await import(`${DIST}/store/sqlite/open-store.js`)
const { saveVectors } = await import(`${DIST}/store/sqlite/vectors.js`)
const { vectorIndexOf } = await import(`${DIST}/store/sqlite/vector-index.js`)

const pool = new DatabaseSync(`file:${SOURCE}?immutable=1`, { readOnly: true })
const rows = pool
  .prepare("SELECT vector FROM embeddings WHERE model = 'local:embeddinggemma:768' LIMIT 1700")
  .all()
  .map(({ vector }) => new Float32Array(vector.buffer.slice(vector.byteOffset, vector.byteOffset + vector.byteLength)))
const context = await openStoreContext({ path: PATH })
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
const vectors = []
for (let n = 0; n < 1600; n++) {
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
  if (n < 1500) vectors.push({ hash: `h${n}`, vector: rows[n] })
}
saveVectors(context, "local:embeddinggemma:768", 768, vectors)
database.exec("COMMIT")
const later = rows.slice(1500, 1600).map((vector, n) => ({ hash: `h${1500 + n}`, vector: Array.from(vector) }))
const queries = rows.slice(1600, 1700).map((vector) => Array.from(vector))
writeFileSync(`${PATH}.json`, JSON.stringify({ later, queries }))
process.stdout.write(`${JSON.stringify({ index: vectorIndexOf(database, "local:embeddinggemma:768") })}\n`)
database.close()
