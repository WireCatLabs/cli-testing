import { existsSync } from "node:fs"
import { createRequire } from "node:module"
import { DatabaseSync } from "node:sqlite"

const CORE = "/home/leemour/Projects/AI/cli-core-wt-search-perf/"
const DB = "/var/tmp/claude/claude-1000/s/616923935944/scratchpad/vecprobe/vec.db"
const ROWS = Number(process.env.ROWS ?? 300_000)
const CHATS = 3_000
const DIMS = 768

const require = createRequire(CORE)
const { extensionFor } = await import(require.resolve("@wirecat/cli-core-sqlite"))
const fresh = !existsSync(DB)
const db = new DatabaseSync(DB, { allowExtension: true })
db.loadExtension(extensionFor({ musl: false }))

const unit = () => {
  const v = new Float32Array(DIMS)
  let s = 0
  for (let i = 0; i < DIMS; i++) {
    v[i] = Math.random() - 0.5
    s += v[i] * v[i]
  }
  s = Math.sqrt(s)
  for (let i = 0; i < DIMS; i++) v[i] /= s
  return v
}
const bytes = (v) => new Uint8Array(v.buffer)

if (fresh) {
  db.exec(`CREATE VIRTUAL TABLE v USING vec0(kind text partition key, account integer partition key,
    chat integer, occurred_at integer, embedding float[${DIMS}] distance_metric=cosine, +hash text)`)
  const insert = db.prepare("INSERT INTO v (rowid, kind, account, chat, occurred_at, embedding, hash) VALUES (?, 'message', 1, ?, ?, ?, 'h')")
  db.exec("BEGIN")
  for (let n = 1; n <= ROWS; n++) {
    // Messages come in time order across many chats, as a sync saves them: one chat's rows spread over every chunk.
    insert.run(BigInt(n), BigInt(n % CHATS), BigInt(n), bytes(unit()))
    if (n % 50_000 === 0) {
      db.exec("COMMIT")
      db.exec("BEGIN")
      console.log(`inserted ${n}`)
    }
  }
  db.exec("COMMIT")
}

const knn = (chat, k) => {
  const sql = `SELECT rowid, distance FROM v WHERE embedding MATCH ? AND k = ? AND kind = 'message' AND account = ?${chat === undefined ? "" : " AND chat = ?"}`
  const args = [bytes(unit()), BigInt(k), 1n, ...(chat === undefined ? [] : [BigInt(chat)])]
  const at = performance.now()
  const rows = db.prepare(sql).all(...args)
  return { ms: performance.now() - at, rows: rows.length }
}

knn(undefined, 100)
for (let i = 0; i < 3; i++) {
  const all = knn(undefined, 100)
  // cli-core's searchIndex asks vec0 for at least 100 rows, a person's chat (3 hits) too.
  const one = knn(7, 100)
  console.log(`all chats: ${all.ms.toFixed(0)} ms (${all.rows}); one chat: ${one.ms.toFixed(0)} ms (${one.rows})`)
}
db.close()
