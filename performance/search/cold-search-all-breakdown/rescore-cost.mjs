// Cold cost of rescoring N candidates by their full vectors (hash lookup + embeddings row), read-only.
// The candidates are random rows of the message partition, as a 1-bit prefilter's top N would be scattered.
// usage: node rescore-cost.mjs <account> <N>   (drop the page cache before each run)
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const [account, nArg] = process.argv.slice(2)
const N = Number(nArg)
const io = () => {
  const m = /read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))
  return Number(m?.[1] ?? 0)
}
const db = new DatabaseSync(`${process.env.HOME}/.local/share/WireCat/wirecat.db`, { readOnly: true })
const ids = db
  .prepare(
    "SELECT rowids FROM vector_index_int8_2_chunks WHERE partition00 = 'message' AND partition01 = ? ORDER BY random() LIMIT ?",
  )
  .all(Number(account), Math.ceil(N / 1024) + 4)
  .flatMap(({ rowids }) =>
    Array.from(new BigInt64Array(rowids.buffer.slice(rowids.byteOffset, rowids.byteOffset + rowids.byteLength))),
  )
  .filter((id) => id > 0n)
  .sort(() => Math.random() - 0.5)
  .slice(0, N)
const hashOf = db.prepare("SELECT value00 AS hash FROM vector_index_int8_2_auxiliary WHERE rowid = ?")
const floatOf = db.prepare(
  "SELECT vector FROM embeddings WHERE model = 'local:embeddinggemma:768' AND content_hash = ?",
)
const a = io()
const t = performance.now()
let found = 0
for (const id of ids) {
  const hash = hashOf.get(id)?.hash
  if (hash !== undefined && floatOf.get(hash)) found++
}
console.log(
  `N=${ids.length} found=${found} ${(performance.now() - t).toFixed(0)} ms ${((io() - a) / 1e6).toFixed(1)} MB`,
)
