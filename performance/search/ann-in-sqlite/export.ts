// Copies one partition of a store's vector index (ids, chat, time and vector; no text) into flat files the harness reads,
// so no variant ever opens the store itself. The store is opened read-only with the sqlite-vec it was built with.
//
//   node export.ts <store.db> <sqlite-vec vec0.so> <index table> <kind> <account> <out prefix>
//
// Writes <out prefix>.f32 (n × dims float32, unit length as vec0 keeps them) and <out prefix>.meta (n × 3 int64:
// chunk id, chat, occurred_at).

import { closeSync, openSync, writeSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const [store, extension, table, kind, account, out] = process.argv.slice(2)
if (!store || !extension || !table || !kind || !account || !out)
  throw new Error("usage: export.ts <store.db> <vec0.so> <index table> <kind> <account> <out prefix>")
if (!/^vector_index_\d+$/.test(table)) throw new Error(`not an index table: ${table}`)

const database = new DatabaseSync(`file:${store}?mode=ro`, { readOnly: true, allowExtension: true })
database.loadExtension(extension)
const vectors = openSync(`${out}.f32`, "w")
const meta = openSync(`${out}.meta`, "w")
let count = 0
let dims = 0
const rows = database
  .prepare(`SELECT rowid AS id, chat, occurred_at AS at, embedding FROM ${table} WHERE kind = ? AND account = ?`)
  .iterate(kind, BigInt(account)) as Iterable<{ id: number; chat: number; at: number; embedding: Uint8Array }>
for (const { id, chat, at, embedding } of rows) {
  dims ||= embedding.byteLength / 4
  writeSync(vectors, embedding)
  writeSync(meta, new Uint8Array(BigInt64Array.of(BigInt(id), BigInt(chat), BigInt(at)).buffer))
  count++
}
closeSync(vectors)
closeSync(meta)
database.close()
process.stdout.write(`${JSON.stringify({ count, dims })}\n`)
